"""Author the visible AAA stations and recheck both pretrial gas windows on native s1233."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_abdomen import PINS, ImagingGrid
from build_study import CT_SHA, SHAPE, unit, volume
from delivery import decode_mesh, read_poses
from fit_abdomen import outer_contact_offsets
from geometry import VOXEL_MM
from scipy import ndimage as nd
from skimage.measure import find_contours
from verify_mesh_slicer import (
    PITCH_MM,
    contour_error,
    endpoint_error,
    grid,
    line_landmark,
    loop_segments,
    sampled_segments,
)
from worked_slicer.compact import encoded, expand_chapter

from assetkit.registry import AssetRegistry, BytePin, ExportRef
from med_assets.artifacts import verify_bytes

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
VISIT = HERE.name
PRETRIAL = STUDY / "worked_slicer/pretrial_visits" / VISIT
NATIVE_SWEEP = "worked/sweeps/aortic-screening/sweep.js"
LEGACY_SCENE = f"worked/tours/aaa/{VISIT}.scene.json"
SAVED = 14
FRAMES = 29
CT_LIMIT_MM = 1.5
VISIBLE = {"proximal-aorta": (12, "Proximal aorta"), "mid-aorta": (30, "Mid aorta")}
GUT = {
    "colon": "1c1fb7f2b1684731870ff7fc8d9c1a4d1d2f9f549b26fe2994849c5401d516f6",
    "small_bowel": "69a3dc341d7be1f7f8c355a74077c014e7eb212ad178bfd83178d14d20205d7b",
    "stomach": "4f6675b32030747cd46d8dd5ce04bd63820833217d1a1f10bbcce8efc1d41e65",
}


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def claim(path):
    return {"path": f"{VISIT}/{path.name}", **identity(path.read_bytes())}


def source_route(manifest, player, route):
    path = player / route
    verify_bytes(
        path.read_bytes(), {"path": route, **manifest["routes"][f"/ultrasound-player/{route}"]}
    )
    return path


def crop(volume_data, origin, shape):
    return volume_data[tuple(slice(a, a + n) for a, n in zip(origin, shape, strict=True))]


def native_gas(case, shadow):
    # Recreate the Wave 5B gas derivation from the full source CT and organ labels.
    ct = volume(case / "ct.nii.gz", CT_SHA, "<i2")
    gut = np.zeros(SHAPE, dtype=bool)
    for key, digest in GUT.items():
        gut |= volume(case / f"segmentations/{key}.nii.gz", digest, "u1") > 0
    gas = ((ct < -510) & gut).astype("u1")
    raw = crop(gas, shadow["origin"], shadow["shape"]).tobytes(order="F")
    if gas.sum() != np.count_nonzero(np.frombuffer(raw, "u1")):
        raise ValueError("Native gas was clipped by the registered media crop")
    return gas, raw


def registered_track(native, station, skin, depth_mm):
    """Carry the native transects through the labeled stop and seat the AP probe on the fitted skin."""
    imaging = ImagingGrid(depth_mm)
    pitch = imaging.x[0, 1] - imaging.x[0, 0]
    origin = [imaging.x[0, 0], imaging.y[0, 0]]
    inputs = native[station - 1 : station + 2]
    widths = np.asarray([entry["width"] for entry in inputs])
    beams = np.asarray([entry["beam"] for entry in inputs])
    offsets = (
        np.asarray([np.mean(entry["apSpan"]["endpointsPx"], axis=0) for entry in inputs]) * pitch
        + origin
    )
    centers = (
        np.asarray([entry["contact"] for entry in inputs])
        + (widths * offsets[:, :1] + beams * offsets[:, 1:]) / VOXEL_MM
    )
    normals = np.cross(widths, beams)
    positions = np.linspace(-1, 1, FRAMES)

    def blend(vectors):
        return np.column_stack([np.interp(positions, [-1, 0, 1], axis) for axis in vectors.T])

    centers = blend(centers)
    normals = np.asarray([unit(vector) for vector in blend(normals)])
    # The flat probe basis follows the anatomical AP direction within each native section plane.
    anterior = np.array([0.0, 1.0, 0.0])
    beams = np.asarray([unit(-anterior + normal * (normal @ anterior)) for normal in normals])
    widths = np.cross(beams, normals)
    offsets = outer_contact_offsets(*skin, centers, beams)
    contacts = centers + offsets[:, None] * beams / VOXEL_MM
    error = float(np.abs(outer_contact_offsets(*skin, contacts, beams)).max())
    if error > 0.01:
        raise ValueError("Registered probe center misses the fitted exterior")
    return [
        dict(
            contact=c.tolist(),
            width=w.tolist(),
            beam=b.tolist(),
            fieldWidthMm=172,
            fieldDepthMm=depth_mm,
        )
        for c, w, b in zip(contacts, widths, beams, strict=True)
    ], error


def sample_native(vol, points):
    return nd.map_coordinates(vol, points, order=1, output=np.float32, prefilter=False)


def saved_reference(mask, pose, measure):
    lateral, depth, source = axis_grid = grid(pose, VOXEL_MM)
    values = sample_native(mask, source)
    lines = [
        curve[:, ::-1] * PITCH_MM + [lateral[0], depth[0]] for curve in find_contours(values, 0.5)
    ]
    segments = [edge for curve in lines for edge in zip(curve[:-1], curve[1:], strict=True)]
    contour = sampled_segments(segments, pose)
    if not measure:
        return contour, [], None
    at, endpoints = line_landmark(values, axis_grid, "depth", [None, None])
    mark = dict(id="ap", label="AP span", axis="depth", atMm=at, part="aorta")
    return contour, [mark], endpoints


def visibility(mask, gas, pose):
    # Match the player grid while reading the full native label volumes independently.
    pitch = pose["fieldDepthMm"] / 336
    lateral, depth = np.meshgrid((np.arange(500) - 249.5) * pitch, (np.arange(350) - 6.5) * pitch)
    c, w, b = (np.asarray(pose[key])[:, None, None] for key in ("contact", "width", "beam"))
    source = c + (w * lateral + b * depth) / VOXEL_MM
    field = (
        (np.abs(lateral) <= pose["fieldWidthMm"] / 2)
        & (depth >= 0)
        & (depth <= pose["fieldDepthMm"])
    )
    target = (sample_native(mask, source) >= 0.5) & field
    barrier = (sample_native(gas, source) >= 0.5) & field
    hidden = target & np.maximum.accumulate(barrier, axis=0)
    return dict(
        targetPixels=int(target.sum()),
        exposedPixels=int((target & ~hidden).sum()),
        gasOverlapPixels=int((target & barrier).sum()),
    )


def resolve_parts(parts):
    registry = AssetRegistry.discover(REPO)
    paths = {}
    for part in parts:
        export = registry.require_export(ExportRef.from_json(part["ref"], context=part["id"]), expected=BytePin(part["sha256"], part["bytes"]))
        path = export.local_path
        if path is None:
            raise ValueError(f"Section requires local mesh bytes for {export.ref.key}")
        verify_bytes(path.read_bytes(), {"path": str(path), **part})
        paths[part["id"]] = path
    return paths


def visible_chapter(chapter_id, title, poses, marks, parts):
    fields = [
        name
        for name in ("contact", "width", "beam")
        if any(p[name] != poses[SAVED][name] for p in poses)
    ]
    return dict(
        id=chapter_id,
        title=title,
        observation="Identify the anterior and posterior boundaries of the visible aortic section.",
        viewImage="aaa-indeterminate-visible.svg",
        acquisition="runtime-slicer",
        frames=FRAMES,
        evidenceFrame=SAVED,
        parts=parts,
        requiredParts=["aorta"],
        marks=marks,
        exceptions=[],
        stepMm=0,
        pose=poses[SAVED],
        poseTimeline={
            "fields": fields,
            "rows": [[pose[field] for field in fields] for pose in poses],
        },
    )


def author(case, manifest_path, player, pretrial_bundle, batch_bundle):
    declaration = read(PRETRIAL / "visit.json")
    manifest_raw = manifest_path.read_bytes()
    if sha256(manifest_raw).hexdigest() != declaration["baselineManifest"]:
        raise ValueError("Expected the pinned Wave 5B packed Gallery manifest")
    manifest = json.loads(manifest_raw)
    path = source_route(manifest, player, NATIVE_SWEEP)
    native = read_poses(path)
    source = manifest["routes"][f"/ultrasound-player/{NATIVE_SWEEP}"]
    legacy = read(source_route(manifest, player, LEGACY_SCENE))
    record = declaration["record"]
    config = record["workedSlicer"]
    if config["coordinates"]["voxelMm"] != VOXEL_MM:
        raise ValueError("Native s1233 sampling changed")
    parts = resolve_parts(config["parts"])
    skin = decode_mesh(parts["torso"].read_bytes(), parts["torso"])
    next(row for row in config["parts"] if row["id"] == "aorta")["label"] = "Aortic boundary"
    limited = config["chapters"]
    shadow = limited[0]["shadow"]
    mask = volume(case / "segmentations/aorta.nii.gz", PINS["aorta"], "u1")
    gas, gas_crop = native_gas(case, shadow)
    if identity(gas_crop) != {
        k: declaration["media"][shadow["file"]][k] for k in ("sha256", "bytes")
    }:
        raise ValueError("Reconstructed native bowel gas differs from the pretrial media")
    out = batch_bundle / VISIT
    out.mkdir(parents=True, exist_ok=True)
    for key, old in {**declaration["media"], **declaration["evidence"]}.items():
        original = pretrial_bundle / old["path"]
        destination = out / original.name
        destination.write_bytes(verify_bytes(original.read_bytes(), old))
        table = declaration["media"] if key in declaration["media"] else declaration["evidence"]
        table[key] = claim(destination)

    report = dict(
        baselineManifestSha256=declaration["baselineManifest"],
        sourceSweepSha256=source["sha256"],
        nativeAortaSha256=PINS["aorta"],
        nativeCtSha256=CT_SHA,
        nativeBowelMaskSha256=GUT,
        registeredGasSha256=identity(gas_crop)["sha256"],
        samplePitchMm=PITCH_MM,
        limitMm=CT_LIMIT_MM,
        frame=SAVED,
        chapters={},
        calipers={},
    )
    track = read(STUDY / "aortic-screening-track.json")
    visible, references = [], {}
    for chapter_id, (station, title) in VISIBLE.items():
        poses, contact_error = registered_track(native, station, skin, track["sectorDepthMm"])
        contour, marks, endpoints = saved_reference(mask, poses[SAVED], measure=True)
        visible.append(visible_chapter(chapter_id, title, poses, marks, list(parts)))
        references[chapter_id] = contour, endpoints
        report["chapters"][chapter_id] = dict(
            sourceStation=station, fittedContactErrorMm=contact_error
        )
    for chapter in limited:
        chapter_id = chapter["id"]
        if chapter["shadow"] != shadow or chapter["marks"] or chapter["evidenceFrame"] != SAVED:
            raise ValueError(f"Changed pretrial scope for {chapter_id}")
        contour, _, _ = saved_reference(mask, chapter["pose"], measure=False)
        references[chapter_id] = contour, None
        legacy_pose = dict(legacy[chapter_id]["frames"][SAVED], fieldWidthMm=172, fieldDepthMm=218)
        old_visibility = visibility(mask, gas, legacy_pose)
        if old_visibility["exposedPixels"] < 200:
            raise ValueError(
                f"Legacy pose did not provide a decisive negative probe for {chapter_id}"
            )
        report["chapters"][chapter_id] = dict(legacyNegative=old_visibility)

    config["chapters"] = visible + limited
    request = dict(
        mmPerUnit=VOXEL_MM,
        meshes=[
            dict(
                id="aorta",
                path=str(parts["aorta"].relative_to(REPO)),
                **identity(parts["aorta"].read_bytes()),
            )
        ],
        chapters=[
            dict(id=row["id"], pose=row["pose"], parts=["aorta"], marks=row["marks"])
            for row in config["chapters"]
        ],
    )
    request_path = out / "runtime-request.json"
    write(request_path, request)
    result = subprocess.check_output(
        ["node", STUDY / "mesh-slicer-cuts.mjs", request_path.resolve()], cwd=REPO
    )
    (out / "runtime-cuts.json").write_bytes(result)
    captures = json.loads(result)
    lengths = {}
    for authored in config["chapters"]:
        chapter = expand_chapter(authored)
        chapter_id, pose = chapter["id"], chapter["pose"]
        contour, endpoints = references[chapter_id]
        measurement = endpoints is not None
        runtime = captures[chapter_id]["sections"]["aorta"]
        check = report["chapters"][chapter_id]
        check["contours"] = {
            "aorta": contour_error(
                contour,
                sampled_segments(loop_segments(runtime.get("loops", [])), pose),
                CT_LIMIT_MM,
            )
            | {"runtimeStatus": runtime["status"]}
        }
        check["calipers"] = {}
        check["visibility"] = [visibility(mask, gas, frame) for frame in chapter["poses"]]
        if any(
            frame["targetPixels"] < 200
            or frame["gasOverlapPixels"]
            or frame["exposedPixels"] != (frame["targetPixels"] if measurement else 0)
            for frame in check["visibility"]
        ):
            raise ValueError(
                f"Native gas visibility disagrees with the teaching chapter {chapter_id}"
            )
        report["calipers"][chapter_id] = {}
        if measurement:
            candidate = captures[chapter_id]["calipers"]["ap"]
            caliper = endpoint_error(endpoints, candidate, CT_LIMIT_MM, pose)
            caliper["candidateLengthMm"] = candidate.get("lengthMm")
            check["calipers"]["ap"] = caliper
            report["calipers"][chapter_id]["ap"] = dict(
                endpointsMm=endpoints, lengthMm=caliper["referenceLengthMm"]
            )
            if not caliper["pass"]:
                raise ValueError(f"Native AP endpoints fall outside tolerance for {chapter_id}")
            lengths[chapter_id] = candidate["lengthMm"]
            authored["measurement"] = f"AP span {lengths[chapter_id]:.1f} mm"
        if runtime["status"] != "section" or not check["contours"]["aorta"]["pass"]:
            raise ValueError(f"Native contour falls outside tolerance for {chapter_id}")

    ct_report = out / "ct-accuracy.json"
    write(ct_report, report | {"pass": True})
    declaration["evidence"]["ctAccuracy"] = claim(ct_report)
    adapter = PRETRIAL / "acquisition.js"
    declaration["adapter"] = {
        "source": adapter.relative_to(REPO).as_posix(),
        **identity(adapter.read_bytes()),
    }
    declaration["proposedExceptions"][0]["decision"] = "proposed"
    declaration["verification"] = dict(
        accuracy="ctAccuracy",
        fullShadow="native-acquisition",
        missingMesh=[
            dict(
                affected=chapter_id,
                part="aorta",
                healthy="proximal-aorta",
                healthyVisit="aaa-positive",
            )
            for chapter_id in ("proximal-aorta", "anterior-distal-attempt", "lateral-distal-repeat")
        ],
    )
    measured = f"{lengths['proximal-aorta']:.1f} mm proximal · {lengths['mid-aorta']:.1f} mm mid"
    canonical_case = next(
        row for row in read(STUDY / "cases/vascular/cases.json") if row["id"] == VISIT
    )
    record["views"].insert(
        0,
        dict(
            canonical_case["views"][0],
            measurement=measured,
            caption="These registered spans cover the two visible levels. The schematic illustrates their locations.",
        ),
    )
    record["summary"] = (
        "Measure the visible proximal and mid aorta. Compare the two approaches to the obscured distal target."
    )
    record["impression"] = (
        f"Indeterminate modeled screen. The visible proximal aorta is undilated and measures {lengths['proximal-aorta']:.1f} mm AP. "
        f"The visible mid aorta measures {lengths['mid-aorta']:.1f} mm AP. "
        "The distal infrarenal aorta and bifurcation remain unevaluable after repeat imaging. "
        "Distal AP diameter and the maximum for the complete aorta are withheld."
    )
    config["reportSummary"] = dict(
        requires=list(VISIBLE),
        unavailable="Indeterminate modeled screen. The saved proximal and mid AP spans are unavailable. "
        "The distal AP diameter and complete-aorta maximum remain withheld.",
    )
    record["limitations"] = (
        "The visible calipers measure the modeled boundary registered to s1233. Bowel gas obscures the distal target on both approaches."
    )
    destination = HERE / "visit.json"
    destination.write_bytes(encoded(declaration))
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in (
        "s1233_case",
        "packed_manifest",
        "portable_player",
        "pretrial_bundle",
        "batch_bundle",
    ):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    print(
        author(
            args.s1233_case,
            args.packed_manifest,
            args.portable_player,
            args.pretrial_bundle,
            args.batch_bundle,
        )
    )


if __name__ == "__main__":
    main()
