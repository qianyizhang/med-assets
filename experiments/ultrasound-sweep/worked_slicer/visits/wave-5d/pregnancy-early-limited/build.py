"""Build and check the limited early-pregnancy declaration against its frozen Worked recipe."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_early_pregnancy import maternal_bladder
from delivery import decode_mesh
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM
from med_assets.artifacts import verify_bytes
from scipy.ndimage import distance_transform_edt
from skimage.measure import find_contours
from verify_mesh_slicer import PITCH_MM, contour_error, grid, loop_segments, sampled_segments
from worked_slicer.compact import encoded
from worked_slicer.early_adnexa import SOURCES, placement

from assetkit.registry import AssetRegistry, RecordExportRef
from models.pregnancy_early_limited_ultrasound.rebuild import (
    VAGINAL_CENTRE,
    VAGINAL_RADII,
    cavity,
    follicles,
    ovary,
    uterus_without_sac,
    vaginal_canal,
)

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
VISIT = HERE.name
MANIFEST_SHA = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT_SHA = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
LIMIT_MM = 0.5
VARIANT = "pregnancy_early_limited_ultrasound"
ADNEXA = "pregnancy_early_normal_worked"
CHAPTER_PARTS = {
    "ta-orientation": ("uterus", "empty-cavity", "maternal-bladder", "torso"),
    "tv-location": ("uterus", "empty-cavity", "vaginal-canal", "torso"),
    "left-adnexa": ("uterus", "left-ovary", "left-follicles", "vaginal-canal", "torso"),
    "right-adnexa": ("uterus", "right-ovary", "right-follicles", "vaginal-canal", "torso"),
    "right-adnexal-repeat": ("uterus", "right-ovary", "right-follicles", "vaginal-canal", "torso"),
    "posterior-pelvis": ("uterus", "vaginal-canal", "torso"),
}
PARTS = {
    "uterus": (VARIANT, "r01", "Uterus and cervix", "muscle", "#d391ac", 0.66),
    "empty-cavity": (VARIANT, "r01", "Empty endometrial cavity", "lumen", "#b5c2f2", 0.92),
    "maternal-bladder": (
        "pregnancy_early_ultrasound_context",
        "r02",
        "Maternal bladder",
        "fluid",
        "#70acd8",
        0.44,
    ),
    "left-ovary": (ADNEXA, "r01", "Left ovary", "gland", "#d6866f", 0.83),
    "left-follicles": (ADNEXA, "r01", "Left ovarian follicles", "fluid", "#8cdde0", 0.89),
    "right-ovary": (ADNEXA, "r01", "Right ovary", "gland", "#d6866f", 0.83),
    "right-follicles": (ADNEXA, "r01", "Right ovarian follicles", "fluid", "#8cdde0", 0.89),
    "vaginal-canal": (VARIANT, "r01", "Modeled vaginal canal", None, "#bb8eaa", 0.23),
    "torso": ("pregnancy_first_ultrasound", "early-torso-r02", "Maternal exterior", None, "#d7aa8e", 0.12),
}


def identity(payload):
    return {"sha256": sha256(payload).hexdigest(), "bytes": len(payload)}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def claim(path):
    return {"path": f"limited/{path.name}", "bundle": "batch", **identity(path.read_bytes())}


def frozen_data(manifest_path, player, worked_receipt):
    manifest = manifest_path.read_bytes()
    if identity(manifest)["sha256"] != MANIFEST_SHA:
        raise ValueError("The Worked manifest differs from the independent Wave 5B pin")
    receipt = worked_receipt.read_bytes()
    if identity(receipt)["sha256"] != RECEIPT_SHA:
        raise ValueError("The canonical Worked receipt differs from the Wave 5B pin")
    routes = json.loads(manifest)["routes"]
    files = [
        f"worked/tours/pregnancy-early/{VISIT}-sweep.html",
        "worked/cases/pregnancy/views/early-limited-01.svg",
        "worked/cases/pregnancy/views/early-limited-02.svg",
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
    for key, (owner, revision, label, tissue, color, opacity) in PARTS.items():
        path = f"models/{owner}/asset.record.json"
        asset = load_recipe_asset(REPO / path)["assetId"]
        ref = dict(asset=asset, revision=revision, export=SOURCES.get(key, key))
        lookup = RecordExportRef.model_validate(dict(record=path, **ref))
        _, _, export = registry.require_record_export(lookup)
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
            **placement(key),
        )
        paths[key] = source
    return parts, paths


def vaginal_offset(contact, beam):
    origin = (contact - VAGINAL_CENTRE) / VAGINAL_RADII
    direction = beam / VAGINAL_RADII
    aa = direction @ direction
    ab = origin @ direction
    bb = origin @ origin - 1
    discriminant = ab * ab - aa * bb
    if discriminant < 0:
        raise ValueError("The frozen image plane does not reach the modeled canal")
    return float((-ab + np.sqrt(discriminant)) / aa)


def build_chapter(legacy, parts, torso):
    source = legacy["chapter"]
    chapter_id, saved = source["id"], source["evidenceFrame"]
    if saved != 8 or source["frames"] != 17 or source.get("measure") or source.get("signal"):
        raise ValueError(f"Frozen saved frame or withheld measurement changed: {chapter_id}")
    poses, probes, checks = [], [], []
    raster = legacy["raster"]
    span_x, span_y = raster["spanX"], raster["spanY"]
    vaginal = source.get("vaginal", False)
    for frame in legacy["frames"]:
        plane = frame["plane"]
        contact, target, width, beam, normal = (
            np.asarray(plane[key]) for key in ("contact", "target", "width", "beam", "normal")
        )
        crop = target - beam * span_y / 2
        if vaginal:
            shift = vaginal_offset(contact, beam)
            fitted = contact + beam * shift
            contact_error = abs(vaginal_canal(fitted))
            if uterus_without_sac(fitted) <= 0:
                raise ValueError(f"Vaginal probe crosses the cervix: {chapter_id}")
        else:
            (shift,) = outer_contact_offsets(*torso, [contact / VOXEL_MM], [beam])
            fitted = contact + beam * shift
            contact_error = abs(outer_contact_offsets(*torso, [fitted / VOXEL_MM], [beam])[0])
        coplanar_error = abs(float((fitted - crop) @ normal))
        if max(contact_error, coplanar_error) > 0.01:
            raise ValueError(f"Probe is off its source surface or plane: {chapter_id}")
        depth = float((target - fitted) @ beam + span_y / 2)
        poses.append(
            dict(
                contact=(crop / VOXEL_MM).tolist(),
                width=width.tolist(),
                beam=beam.tolist(),
                fieldWidthMm=span_x,
                fieldDepthMm=span_y,
            )
        )
        probes.append(
            dict(
                contact=(fitted / VOXEL_MM).tolist(),
                width=width.tolist(),
                beam=beam.tolist(),
                probe="endocavitary" if vaginal else "curved",
                sectorHalfAngleDeg=float(np.rad2deg(np.arctan(raster["tangent"]))),
                fieldWidthMm=2 * raster["halfAperture"],
                fieldDepthMm=depth,
            )
        )
        checks.append(
            dict(
                originalContactMm=contact.tolist(),
                fittedContactMm=fitted.tolist(),
                fitTravelMm=shift,
                surfaceErrorMm=float(contact_error),
                coplanarErrorMm=coplanar_error,
            )
        )
    active = CHAPTER_PARTS[chapter_id]
    chapter = dict(
        id=chapter_id,
        title=source["title"],
        observation=source["observation"],
        viewImage=source["viewImage"],
        acquisition="runtime-slicer",
        frames=source["frames"],
        evidenceFrame=saved,
        parts=list(active),
        requiredParts=[key for key in active if not parts[key]["displayOnly"]],
        marks=[],
        exceptions=[],
        stepMm=0,
        pose=poses[saved],
        poseTimeline=dict(
            fields=["contact", "width", "beam"],
            rows=[[pose[k] for k in ("contact", "width", "beam")] for pose in poses],
        ),
        probePoses=probes,
    )
    if "measurement" in source:
        chapter["measurement"] = source["measurement"]
    if shadow := source.get("shadow"):
        chapter["acousticWindow"] = dict(
            targetMm=shadow["target"],
            shiftMm=shadow["shift"],
            halfWidthMm=shadow["width"],
            startMm=-source["span"] * 0.3,
            spread=0.19,
        )
    return chapter, poses, checks


def source_field(part, points):
    named = {
        "uterus": uterus_without_sac,
        "empty-cavity": cavity,
        "maternal-bladder": maternal_bladder,
    }
    if part in named:
        return named[part](points)
    side, structure = part.split("-")
    return (ovary if structure == "ovary" else follicles)(side, points)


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


def visible_contour(points, probe, crop, window):
    x, y = points.T
    return points[projected_sector(x, y, crop, probe) & ~obscured(window, crop, x, y)]


def verify_cuts(chapters, poses, parts, paths, out):
    saved = [
        (chapter, frame)
        for chapter in chapters
        for frame in range(chapter["evidenceFrame"] - 2, chapter["evidenceFrame"] + 3)
    ]
    cut_parts = set(key for chapter in chapters for key in chapter["requiredParts"])
    request = dict(
        mmPerUnit=VOXEL_MM,
        meshes=[
            dict(id=key, path=paths[key].relative_to(REPO).as_posix(), sha256=parts[key]["sha256"])
            | ({"meshToVoxel": parts[key]["meshToVoxel"]} if "meshToVoxel" in parts[key] else {})
            for key in sorted(cut_parts)
        ],
        chapters=[
            dict(
                id=f"{ch['id']}/{frame}",
                pose=poses[ch["id"]][frame],
                parts=ch["requiredParts"],
                marks=[],
            )
            for ch, frame in saved
        ],
    )
    request_path = out / "runtime-request.json"
    write(request_path, request)
    raw = subprocess.check_output(["node", STUDY / "mesh-slicer-cuts.mjs", request_path], cwd=REPO)
    (out / "runtime-cuts.json").write_bytes(raw)
    sampled = json.loads(raw)
    result = {row["id"]: {} for row in chapters}
    for ch, frame in saved:
        key = ch["id"]
        crop = poses[key][frame]
        probe = ch["probePoses"][frame]
        window = ch.get("acousticWindow")
        x, y, points = grid(crop, VOXEL_MM)
        comparisons = {}
        for part, actual in sampled[f"{key}/{frame}"]["sections"].items():
            values = source_field(part, points * VOXEL_MM)
            curves = [
                curve[:, ::-1] * PITCH_MM + [x[0], y[0]] for curve in find_contours(values, 0)
            ]
            segments = [
                edge for curve in curves for edge in zip(curve[:-1], curve[1:], strict=True)
            ]
            reference = sampled_segments(segments, crop)
            candidate = sampled_segments(loop_segments(actual.get("loops", [])), crop)
            raw_check = contour_error(reference, candidate, LIMIT_MM)
            visible_check = contour_error(
                visible_contour(reference, probe, crop, window),
                visible_contour(candidate, probe, crop, window),
                LIMIT_MM,
            )
            comparisons[part] = dict(
                raw_check, runtimeStatus=actual["status"], visibleContour=visible_check
            )
            if (
                actual["status"] == "unavailable"
                or not raw_check["pass"]
                or not visible_check["pass"]
            ):
                raise ValueError(f"{key} frame {frame}, {part}: {comparisons[part]}")
        result[key][str(frame)] = comparisons
    return {
        key: dict(
            contours=entries[str(next(ch["evidenceFrame"] for ch in chapters if ch["id"] == key))],
            adjacentFrames=entries,
        )
        for key, entries in result.items()
    }


def shadow_witness(chapters, poses, frozen):
    result = {}
    for legacy in frozen["chapters"]:
        key = legacy["chapter"]["id"]
        if key not in ("left-adnexa", "right-adnexa", "right-adnexal-repeat"):
            continue
        chapter = next(ch for ch in chapters if ch["id"] == key)
        window = chapter.get("acousticWindow")
        side = key.split("-")[0]
        frames = []
        for frame, crop in enumerate(poses[key]):
            span_x, span_y = crop["fieldWidthMm"], crop["fieldDepthMm"]
            x, y = np.meshgrid(
                np.arange(280) * span_x / 280 - span_x / 2, np.arange(160) * span_y / 160
            )
            points = (
                np.asarray(crop["contact"])[:, None, None] * VOXEL_MM
                + np.asarray(crop["width"])[:, None, None] * x
                + np.asarray(crop["beam"])[:, None, None] * y
            )
            sector = projected_sector(x, y, crop, chapter["probePoses"][frame])
            target = (ovary(side, points) < 0) & sector
            shadow = obscured(window, crop, x, y)
            hidden, visible = target & shadow, target & ~shadow
            labels = legacy["frames"][frame]
            counts = dict(
                unshadowedPixels=int(target.sum()),
                hiddenPixels=int(hidden.sum()),
                visiblePixels=int(visible.sum()),
                frozenVisiblePixels=labels["targetPixels"],
                frozenUnshadowedPixels=labels["unmaskedTargetPixels"],
            )
            if counts["unshadowedPixels"] < 3000 or counts["visiblePixels"] < 400:
                raise ValueError(f"No ordinary ovarian control under {key}/{frame}: {counts}")
            if (window is None) != (counts["hiddenPixels"] == 0):
                raise ValueError(f"Unmatched acoustic limitation under {key}/{frame}: {counts}")
            if abs(counts["visiblePixels"] - counts["frozenVisiblePixels"]) > 2:
                raise ValueError(f"Saved ovarian visibility shifted under {key}/{frame}: {counts}")
            frames.append(counts)
            if frame == chapter["evidenceFrame"]:
                stroma = follicles(side, points) > 0
                result[key] = dict(
                    frame=frame,
                    hiddenSamples=interior_samples(hidden & stroma, x, y),
                    visibleSamples=interior_samples(visible & stroma, x, y),
                    allFrames=frames,
                    **counts,
                )
    first, repeat = (result[key] for key in ("right-adnexa", "right-adnexal-repeat"))
    if not 0 < first["visiblePixels"] < repeat["visiblePixels"] < repeat["unshadowedPixels"]:
        raise ValueError(
            "The oblique repeat must improve visibility while retaining the blind spot"
        )
    return {
        "pass": True,
        "grid": [280, 160],
        "scope": "Frozen acoustic mask, independent analytic ovary and same-plane no-shadow control",
        "chapters": result,
    }


def interior_samples(mask, x, y):
    depth = distance_transform_edt(mask)
    if not depth.max():
        return []
    count = min(5, int(np.count_nonzero(depth >= depth.max() * 0.8)))
    candidates = np.argpartition(depth.ravel(), -count)[-count:]
    rows, cols = np.unravel_index(candidates, depth.shape)
    return np.column_stack((x[rows, cols], y[rows, cols])).round(4).tolist()


def author(manifest, player, batch, visit, worked_receipt):
    out = batch / "limited"
    out.mkdir(parents=True, exist_ok=True)
    frozen, sources = frozen_data(manifest, player, worked_receipt)
    parts, paths = read_parts()
    torso = decode_mesh(paths["torso"].read_bytes(), paths["torso"])
    chapters, poses, contacts = [], {}, {}
    for legacy in frozen["chapters"]:
        chapter, track, measured = build_chapter(legacy, parts, torso)
        chapters.append(chapter)
        poses[chapter["id"]] = track
        contacts[chapter["id"]] = measured
    if tuple(poses) != tuple(CHAPTER_PARTS):
        raise ValueError("Frozen limited-pregnancy timeline changed")
    accuracy = verify_cuts(chapters, poses, parts, paths, out)
    shadow = shadow_witness(chapters, poses, frozen)
    evidence = {
        "authoredAccuracy": out / "authored-accuracy.json",
        "acoustic-window": out / "shadow-witness.json",
    }
    write(
        evidence["authoredAccuracy"],
        dict(
            limitMm=LIMIT_MM,
            samplePitchMm=PITCH_MM,
            baselineManifestSha256=MANIFEST_SHA,
            frozenSources=sources,
            chapters=accuracy,
            probeContact=contacts,
            calipers={chapter["id"]: {} for chapter in chapters},
            caliperScope="No sac or embryo is established. All saved caliper and rate endpoints are withheld.",
        )
        | {"pass": True},
    )
    write(evidence["acoustic-window"], shadow)
    record = frozen["record"]
    record["workedSlicer"] = dict(
        coordinates=dict(
            rasMmFromVoxel=[[1.5, 0, 0, 0], [0, 1.5, 0, 0], [0, 0, 1.5, 0], [0, 0, 0, 1]],
            voxelMm=VOXEL_MM,
        ),
        runtimeSource="pregnancy-early-limited-authored",
        mediaRoot=f"wave5d-{VISIT}/",
        material={"mode": "authored-background"},
        parts=list(parts.values()),
        chapters=chapters,
        reportRequires=dict(
            chapters=["tv-location", "left-adnexa", "right-adnexa", "right-adnexal-repeat"],
            unavailable="The saved cavity or adnexal assessment is unavailable. Pregnancy location remains unresolved.",
        ),
    )
    declaration = dict(
        version=2,
        owner="pregnancy",
        familyTitle="Early pregnancy",
        standaloneSweep="pregnancy-early",
        baselineManifest=MANIFEST_SHA,
        workedReceiptSha256=RECEIPT_SHA,
        record=record,
        media={},
        approvedExceptions={},
        evidence={key: claim(path) for key, path in evidence.items()},
        proposedExceptions=[
            dict(
                category="acoustic-phenomenon",
                chapters=["right-adnexa", "right-adnexal-repeat"],
                evidence="acoustic-window",
                decision="proposed",
                scope="The exact localized bowel-shadow mask at both saved right adnexal approaches.",
            )
        ],
        verification=dict(
            accuracy="authoredAccuracy",
            shadow="acoustic-window",
            missingMesh=[
                dict(part="right-ovary", affected="right-adnexal-repeat", healthy="left-adnexa"),
                dict(part="empty-cavity", affected="tv-location", healthy="left-adnexa"),
            ],
        ),
    )
    payload = encoded(declaration)
    if len(payload) > 250_000 or len(payload.splitlines()) > 2500:
        raise ValueError("Compact declaration exceeds the Wave 5D budget")
    visit.write_bytes(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("player", type=Path)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    parser.add_argument("--worked-receipt", type=Path, default=STUDY / "gallery-worked/receipt.json")
    args = parser.parse_args()
    author(args.manifest, args.player, args.batch, args.visit, args.worked_receipt)


if __name__ == "__main__":
    main()
