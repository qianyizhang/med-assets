"""Replay the positive AAA visit against the frozen player and public native s1233 case."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import subprocess
from copy import deepcopy
from importlib import import_module
from pathlib import Path

import numpy as np
from build_abdomen import ImagingGrid, overlay
from build_aortic_screening import PINS, acoustic_interfaces, load_masks
from build_study import CT_SHA, unit, volume
from geometry import LENS_RADIUS_MM, SECTOR_HALF_ANGLE_DEG
from PIL import Image
from verify_mesh_slicer import contour_error, endpoint_error
from worked_slicer.compact import encoded, expand_chapter

PILOT = import_module("worked_slicer.pretrial_visits.aaa-positive.build")
NATIVE = import_module("worked_slicer.visits.abdomen-survey.reference")
HERE = Path(__file__).resolve().parent
REPO = PILOT.REPO
STUDY = PILOT.STUDY
SAVED = PILOT.SAVED
VOXEL_MM = PILOT.VOXELS
SOURCE_FRAMES = list(range(0, 29, 2))
CONTEXT = ["ivc", "vertebrae", "torso"]
MASKS = {"aorta": "aorta", "iliac-left": "iliac_artery_left", "iliac-right": "iliac_artery_right"}
GEOMETRY = {
    "aorta": ("aorta", "ultrasound-r01", "aorta-screening", "Native aorta"),
    "iliac-left": ("iliac_arteries_s1233", "r01", "iliac-artery-left", "Left common iliac artery"),
    "iliac-right": (
        "iliac_arteries_s1233",
        "r01",
        "iliac-artery-right",
        "Right common iliac artery",
    ),
}
STATIONS = {
    "proximal-aorta": ("Proximal suprarenal aorta", "stations", "aorta"),
    "mid-aorta": ("Proximal infrarenal reference", "stations", "aorta"),
    "distal-aorta": ("Distal neck below the sac", "stations", "aorta"),
    "right-iliac-short": ("Right common iliac artery · transverse", "split", "iliac-right"),
    "right-iliac-long": ("Right common iliac artery · longitudinal", "iliacs", "iliac-right"),
    "left-iliac-short": ("Left common iliac artery · transverse", "split", "iliac-left"),
    "left-iliac-long": ("Left common iliac artery · longitudinal", "iliacs", "iliac-left"),
}
HOLD = {
    "reason": "The native s1233 labels leave a gap between the aorta and both common iliacs.",
    "evidence": "native-accuracy",
    "reopen": "Replay a governed, independently reviewed continuous aorta-to-bilateral-iliac junction in the s1233 frame.",
}
CT_GRID = ImagingGrid(218)


def native_asset(key):
    model, revision, export, label = GEOMETRY[key]
    record = REPO / "models" / model / "asset.record.json"
    asset = load_recipe_asset(record)
    (selected,) = [row for row in asset["revisions"] if row["revisionId"] == revision]
    (claim,) = [row for row in selected["exports"] if row["id"] == export]
    part = {
        "id": key,
        "label": label,
        "ref": {
            "asset": asset["assetId"],
            "record": record.relative_to(REPO).as_posix(),
            "revision": revision,
            "export": export,
        },
        "file": key + ".mesh",
        "sha256": claim["sha256"],
        "bytes": claim["bytes"],
        "displayOnly": False,
        "tissue": "lumen",
        "color": "#c96351",
        "opacity": 0.72,
    }
    source = REPO / claim["path"]
    raw = source.read_bytes()
    PILOT.verify(raw, claim)
    return part, source, raw


def pose(contact, width, beam):
    return {
        "contact": np.asarray(contact).tolist(),
        "width": np.asarray(width).tolist(),
        "beam": np.asarray(beam).tolist(),
        "fieldWidthMm": 330,
        "fieldDepthMm": 218,
        "lensRadiusMm": LENS_RADIUS_MM,
        "sectorHalfAngleDeg": SECTOR_HALF_ANGLE_DEG,
    }


def legacy_center(frame):
    pixel = np.mean(frame["calipers"][0]["endpointsPx"], axis=0)
    pitch = CT_GRID.x[0, 1] - CT_GRID.x[0, 0]
    contact, width, beam = [np.asarray(frame[key]) for key in ("contact", "width", "beam")]
    return contact + pitch * ((pixel[0] - 250) * width + (pixel[1] - 12) * beam) / VOXEL_MM


def trunk_poses(frames, skin):
    poses = []
    for index in SOURCE_FRAMES:
        frame = frames[index]
        center, beam = legacy_center(frame), np.asarray(frame["beam"])
        contact = PILOT.surface_contact(skin, center, beam)
        # Move back along the same plane to preserve the legacy cut, then set its
        # origin on the current fitted torso.
        poses.append(pose(contact, frame["width"], beam))
    return poses


def iliac_centerline(mask, center_z):
    levels = np.arange(center_z - 10, center_z + 10)
    return np.array([np.r_[np.argwhere(mask[:, :, z]).mean(axis=0), z] for z in levels])


def iliac_poses(centerline, saved_z, long_axis, skin):
    def center(z):
        return np.array([np.interp(z, centerline[:, 2], values) for values in centerline.T])

    poses = []
    saved = center(saved_z)
    for index in SOURCE_FRAMES:
        delta = (index - SAVED) / SAVED
        axial = saved_z if long_axis else saved_z + delta * 5
        tangent = unit(center(axial - 3) - center(axial + 3))
        anterior_to_posterior = np.array([0.0, -1.0, 0.0])
        beam = unit(anterior_to_posterior - (anterior_to_posterior @ tangent) * tangent)
        lateral = unit(np.cross(tangent, beam))
        target = saved + lateral * delta * 2 if long_axis else center(axial)
        contact = PILOT.surface_contact(skin, target, beam)
        poses.append(pose(contact, tangent if long_axis else lateral, beam))
    return poses


def source_chord(mask, pose_, centered):
    if centered:
        return 0.0, NATIVE.chord(mask, pose_, {"axis": "depth", "atMm": 0.0, "id": "ap"})
    lateral = np.arange(-25.0, 25.01, 0.25)
    depth = np.arange(40.0, 211.0, 0.10)
    samples = NATIVE.sample(mask, pose_, *np.meshgrid(lateral, depth, indexing="ij"))
    transitions = [
        np.flatnonzero(np.diff(row >= 0.5, prepend=False, append=False)) for row in samples
    ]
    lengths = [max(ends[1::2] - ends[::2], default=0) for ends in transitions]
    # Pick the middle of a maximum-width plateau so the two neighboring
    # scanlines give the same answer within the CT sampling precision.
    tied = np.flatnonzero(lengths == np.max(lengths))
    line = float(lateral[tied[len(tied) // 2]])
    return line, NATIVE.chord(mask, pose_, {"axis": "depth", "atMm": line, "id": "ap"})


def compact_ct(key, title, plate, part, poses, at, measurement, legend):
    fields = ["contact", "width", "beam"]
    saved = poses[SAVED // 2]
    return {
        "id": key,
        "title": title,
        "viewImage": f"aaa-positive-{plate}.svg",
        "observation": (
            "Trace the same proximal common iliac segment along its native centerline and recheck the AP span."
            if key.endswith("-long")
            else "Read the outer AP span on the registered native CT section."
        ),
        "acquisition": "ct-raster",
        "frames": PILOT.FRAME_COUNT,
        "evidenceFrame": SAVED,
        "pose": saved,
        "parts": [part, *CONTEXT],
        "requiredParts": [part],
        "marks": [
            {"id": "ap", "label": "AP outer wall", "axis": "depth", "atMm": at, "part": part}
        ],
        "measurement": measurement,
        "exceptions": [],
        "ct": {
            "order": [index // 2 for index in range(PILOT.FRAME_COUNT)],
            "legend": legend,
            "frameTable": {
                "fields": fields,
                "rows": [
                    [number, *(row[name] for name in fields)]
                    for number, row in zip(SOURCE_FRAMES, poses, strict=True)
                ],
                "source": "s1233-native-ct",
                "scan": f"ct/{key}/scan-{{frame:02d}}.webp",
                "overlay": f"ct/{key}/overlay-{{frame:02d}}.webp",
            },
        },
    }


def native_chapters(legacy, meshes, native_masks, parts):
    skin = PILOT.mesh(meshes["torso"][1]).triangles
    palette = {
        part["id"]: {field: part[field] for field in ("id", "label", "color", "opacity")}
        for part in parts
    }
    palette["ivc"]["id"] = "inferior_vena_cava"
    paired_z = {
        key: float(
            legacy_center(legacy[f"{key.removeprefix('iliac-')}-iliac-short"]["frames"][SAVED])[2]
        )
        for key in ("iliac-left", "iliac-right")
    }
    lines = {
        key: iliac_centerline(native_masks[MASKS[key]], round(z)) for key, z in paired_z.items()
    }
    chapters = {}
    for key, (title, plate, part) in STATIONS.items():
        frames = legacy[key]["frames"]
        mask = native_masks[MASKS[part]]
        if part == "aorta":
            poses = trunk_poses(frames, skin)
        else:
            poses = iliac_poses(lines[part], paired_z[part], key.endswith("-long"), skin)
        at, chord = source_chord(mask, poses[SAVED // 2], centered=part != "aorta")
        reading = chord[1][1] - chord[0][1]
        legend = [palette[item] for item in ("vertebrae", "ivc", part)]
        legend[-1] = dict(legend[-1], id=MASKS[part])
        chapters[key] = compact_ct(
            key, title, plate, part, poses, at, f"{reading:.1f} mm AP", legend
        )
    return chapters


def write_ct(output, ct, masks, chapters):
    for chapter in chapters.values():
        key, part = chapter["id"], chapter["marks"][0]["part"]
        legend = chapter["ct"]["legend"]
        artery = MASKS[part]
        selected = {key: masks[key] for key in ("inferior_vena_cava", "vertebrae")}
        selected["aorta"] = masks[artery]
        frames = expand_chapter(deepcopy(chapter))["ct"]["frames"]
        base = output / "ct" / key
        base.mkdir(parents=True, exist_ok=True)
        for number, row in zip(SOURCE_FRAMES, frames, strict=True):
            gray, labels = CT_GRID.sample(row["pose"], ct, selected)
            gray = acoustic_interfaces(gray, row["pose"], CT_GRID, selected)
            labels[artery] = labels["aorta"]
            Image.fromarray(gray).save(base / f"scan-{number:02d}.webp", quality=86, method=3)
            Image.fromarray(overlay(gray, labels, legend)).save(
                base / f"overlay-{number:02d}.webp",
                quality=86,
                method=3,
            )


def candidate_sections(chapters, meshes, output):
    wanted = {part for row in chapters.values() for part in row["requiredParts"]}
    request = {
        "mmPerUnit": VOXEL_MM,
        "meshes": [
            {
                "id": part,
                "path": meshes[part][0].relative_to(REPO).as_posix(),
                "sha256": PILOT.claim(meshes[part][1])["sha256"],
            }
            for part in sorted(wanted)
        ],
        "chapters": [
            {
                "id": key,
                "pose": row["pose"],
                "parts": row["requiredParts"],
                "marks": [] if key in PILOT.POSITIVE else row["marks"],
            }
            for key, row in chapters.items()
        ],
    }
    path = output / "cut-request.json"
    write_json(path, request)
    return json.loads(
        subprocess.check_output(["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(path)], cwd=REPO)
    )


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def sampled_edges(edges, pitch=0.025):
    return np.concatenate(
        [
            np.linspace(a, b, max(2, int(np.ceil(np.linalg.norm(b - a) / pitch))), endpoint=False)
            for a, b in edges
        ]
    )


def authored_chord(section, mark):
    points = PILOT.outer_chord(
        np.asarray([[a, b] for a, b in NATIVE.loop_segments(section["loops"])]),
        mark["axis"],
        mark["atMm"],
    )
    return {
        "status": "measured",
        "lengthMm": points[1] - points[0],
        "endpointsMm": [
            [mark["atMm"], value] if mark["axis"] == "depth" else [value, mark["atMm"]]
            for value in points
        ],
    }


def verify_accuracy(chapters, meshes, masks, legacy, output):
    reference = PILOT.read(output / "aaa" / "positive-reference.json")
    runtime = candidate_sections(chapters, meshes, output)
    results, calipers = {}, {}
    for key, row in chapters.items():
        authored = key in PILOT.POSITIVE
        limit = 0.5 if authored else 1.5
        contours, marks = {}, {}
        source_pose = row["pose"]
        sections = runtime[key]["sections"]
        for part, section in sections.items():
            if authored:
                mesh = PILOT.mesh(meshes[part][1])
                expected = sampled_edges(PILOT.section(mesh, source_pose))
                expected = expected[NATIVE.in_field(expected, source_pose)]
            else:
                expected = NATIVE.section_points(masks[MASKS[part]], source_pose)
            observed = NATIVE.mesh_points(section, source_pose)
            contours[part] = contour_error(expected, observed, limit)
            contours[part]["pass"] &= section["status"] == "section" and len(expected) > 60
        calipers[key] = {}
        for mark, old in zip(row["marks"], legacy[key]["frames"][SAVED]["calipers"], strict=True):
            id_, part = mark["id"], mark["part"]
            if authored:
                expected = reference["calipers"][key][id_]["endpointsMm"]
                observed = authored_chord(sections[part], mark)
            else:
                expected = NATIVE.chord(masks[MASKS[part]], source_pose, mark)
                observed = runtime[key]["calipers"][id_]
            marks[id_] = endpoint_error(expected, observed, limit, source_pose)
            marks[id_]["legacyLengthMm"] = old["millimetres"]
            marks[id_]["candidateLengthMm"] = observed.get("lengthMm")
            calipers[key][id_] = {
                "endpointsMm": expected,
                "lengthMm": float(np.linalg.norm(np.asarray(expected)[1] - expected[0])),
            }
        passed = all(check["pass"] for check in (*contours.values(), *marks.values()))
        results[key] = {
            "reference": "authored-shell" if authored else "native-ct-mask",
            "frame": SAVED,
            "pose": source_pose,
            "limitMm": limit,
            "contours": contours,
            "calipers": marks,
            "pass": passed,
        }
    source_bounds = {
        part: np.flatnonzero(masks[label].any(axis=(0, 1)))[[0, -1]].tolist()
        for part, label in MASKS.items()
    }
    if (
        not max(source_bounds[key][1] for key in ("iliac-left", "iliac-right"))
        < source_bounds["aorta"][0] - 1
    ):
        raise ValueError(
            "The bifurcation hold requires reevaluation against the changed native labels"
        )
    paired_iliac_errors = {}
    for side in ("left", "right"):
        endpoints = []
        for axis in ("short", "long"):
            key = f"{side}-iliac-{axis}"
            row = chapters[key]["pose"]
            endpoints.append(
                np.array(
                    [
                        np.asarray(row["contact"])
                        + (x * np.asarray(row["width"]) + y * np.asarray(row["beam"])) / VOXEL_MM
                        for x, y in calipers[key]["ap"]["endpointsMm"]
                    ]
                )
            )
        difference = np.linalg.norm(endpoints[1] - endpoints[0], axis=1) * VOXEL_MM
        paired_iliac_errors[side] = float(max(difference))
        if max(difference) > 0.001:
            raise ValueError(
                f"The {side} common iliac views no longer share an AP measurement line"
            )
    receipt = {
        "version": 1,
        "baselineManifestSha256": PILOT.MANIFEST,
        "nativeMaskSha256": {part: PINS[label] for part, label in MASKS.items()},
        "ctSha256": CT_SHA,
        "chapters": results,
        "calipers": calipers,
        "pairedIliacEndpointSeparationMm": paired_iliac_errors,
        "heldChapters": {
            "iliac-bifurcation": {
                **HOLD,
                "frame": SAVED,
                "axialVoxelBounds": source_bounds,
            }
        },
        "pass": all(row["pass"] for row in results.values()),
    }
    write_json(output / "accuracy.json", receipt)
    if not receipt["pass"]:
        failures = [key for key, row in results.items() if not row["pass"]]
        raise ValueError("Registered AAA native accuracy failed: " + ", ".join(failures))
    return receipt


def assemble_visit(candidate, legacy, native, output, target, accuracy):
    record = candidate["record"]
    sac = accuracy["calipers"]["sac-maximum"]
    aps = sac["ap"]["lengthMm"]
    transverse = sac["transverse"]["lengthMm"]
    base = next(
        row
        for row in PILOT.read(STUDY / "cases/vascular/cases.json")
        if row["id"] == "aaa-positive"
    )
    record["summary"] = base["summary"]
    record["impression"] = base["impression"].replace(
        "43 mm AP × 46 mm", f"{aps:.1f} mm AP × {transverse:.1f} mm"
    )
    record["limitations"] = (
        "The aneurysm is an authored teaching variant in the native s1233 frame. "
        "The nondilated stations use registered CT sections. The bifurcation retains its ordinary modeled sweep "
        "because the native labels have a gap. The linked acquired image shows a separate patient. "
        "No prior study is modeled, so interval growth is unknown."
    )
    sac_views = {row["image"]: row for row in record["views"]}
    for item in base["views"]:
        if item["image"] in sac_views:
            item.update(sac_views[item["image"]])
    stations, _, _, shorts, longs = base["views"]
    readings = {
        key: f"{accuracy['chapters'][key]['calipers']['ap']['candidateLengthMm']:.1f} mm"
        for key in native
    }
    stations["measurement"] = (
        f"{readings['proximal-aorta']} suprarenal · {readings['mid-aorta']} proximal infrarenal · "
        f"{readings['distal-aorta']} distal neck"
    )
    stations["caption"] += " The listed AP spans use the native registered views."
    for mode, item in (("short", shorts), ("long", longs)):
        item["measurement"] = (
            f"Right {readings[f'right-iliac-{mode}']} · left {readings[f'left-iliac-{mode}']}, outer to outer"
        )
    shorts["caption"] = (
        "The ordinary sweep shows the modeled split. The saved CT sections measure the proximal common iliacs."
    )
    record["views"] = base["views"]
    config = record["workedSlicer"]
    selected = {row["id"]: row for row in config["chapters"]} | native
    for key, row in native.items():
        row["measurement"] = "AP outer wall " + readings[key]
    selected["sac-maximum"]["measurement"] = (
        f"AP outer wall {aps:.1f} mm · Transverse outer wall {transverse:.1f} mm"
    )
    selected["sac-long-axis"]["measurement"] = f"AP outer wall {aps:.1f} mm"
    config["chapters"] = [selected[key] for key in legacy if key in selected]
    config["reportSummary"]["unavailable"] = (
        "The registered sac maximum is unavailable while a required sac shell is missing. "
        "See the separate native aortic and proximal iliac station readings."
    )

    candidate["heldChapters"] = {"iliac-bifurcation": HOLD}
    candidate["proposedExceptions"][0]["decision"] = "Proposed for morning lead approval"
    candidate["verification"] = {
        "accuracy": "native-accuracy",
        "missingMesh": [
            {"part": "aaa-outer-wall", "affected": "sac-maximum", "healthy": "proximal-aorta"},
            {"part": "mural-thrombus", "affected": "sac-maximum", "healthy": "mid-aorta"},
        ],
    }
    source = PILOT.HERE / "acquisition.js"
    candidate["adapter"] = {
        "source": source.relative_to(REPO).as_posix(),
        **PILOT.claim(source.read_bytes()),
    }
    for entry in candidate["modules"].values():
        PILOT.verify((REPO / entry["source"]).read_bytes(), entry)
    material = config["material"]["file"]
    media = {material: PILOT.prepared(output.parent, output / "aaa" / material)}
    for chapter in native.values():
        for frame in expand_chapter(deepcopy(chapter))["ct"]["frames"]:
            for name in (frame["scan"], frame["overlay"]):
                media[name] = PILOT.prepared(output.parent, output / name)
    candidate["media"] = media
    candidate["evidence"] = {
        "authored-reference": PILOT.prepared(
            output.parent, output / "aaa" / "positive-reference.json"
        ),
        "native-accuracy": PILOT.prepared(output.parent, output / "accuracy.json"),
    }
    candidate["proposedExceptions"][0]["evidence"] = "authored-reference"
    raw = encoded(candidate)
    if len(raw) > 250_000 or raw.count(b"\n") > 2_500:
        raise ValueError("AAA visit exceeds the compact declaration budget")
    target.write_bytes(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("portable_player", type=Path)
    parser.add_argument("source_case", type=Path)
    parser.add_argument("batch_bundle", type=Path)
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    args = parser.parse_args()
    release = PILOT.read(args.manifest)
    PILOT.verify(
        args.manifest.read_bytes(),
        {"sha256": PILOT.MANIFEST, "bytes": args.manifest.stat().st_size},
    )
    normal = PILOT.read(PILOT.HERE / "visit.json")
    output = args.batch_bundle / "aaa-positive"
    (output / "aaa").mkdir(parents=True, exist_ok=True)
    legacy = json.loads(
        PILOT.source(release, args.portable_player, "tours/aaa/aaa-positive.scene.json")
    )
    config = normal["record"]["workedSlicer"]
    material = config["material"]
    raw = PILOT.source(
        release, args.portable_player, f"cases/organs/abdomen-s1233/{material['file']}"
    )
    PILOT.verify(raw, material)
    (output / "aaa" / material["file"]).write_bytes(raw)
    authored_parts = config["parts"]
    meshes = {}
    for part in authored_parts:
        model, revision, export, *_ = PILOT.PARTS[part["id"]]
        entry = load_recipe_asset(REPO / 'models' / model / 'asset.record.json')
        (selected,) = (row for row in entry["revisions"] if row["revisionId"] == revision)
        (identity,) = (row for row in selected["exports"] if row["id"] == export)
        path = REPO / identity["path"]
        _, raw = PILOT.asset(part["id"])
        meshes[part["id"]] = (path, raw)
    regenerated, witness = PILOT.positive(
        output,
        material,
        config["coordinates"],
        legacy,
        authored_parts,
        {key: row[1] for key, row in meshes.items()},
    )
    if encoded(regenerated["workedSlicer"]) != encoded(config):
        raise ValueError("Rebuilt authored geometry diverges from the verified C0-A declaration")
    assert witness == output / "aaa" / "positive-reference.json"
    native_parts = []
    for key in GEOMETRY:
        part, source, raw = native_asset(key)
        native_parts.append(part)
        meshes[key] = (source, raw)
    config["parts"] = [*authored_parts, *native_parts]
    masks = load_masks(args.source_case)
    native = native_chapters(legacy, meshes, masks, config["parts"])
    chapters = {row["id"]: row for row in config["chapters"]} | native
    accuracy = verify_accuracy(chapters, meshes, masks, legacy, output)
    write_ct(output, volume(args.source_case / "ct.nii.gz", CT_SHA, "<i2"), masks, native)
    assemble_visit(normal, legacy, native, output, args.visit, accuracy)
    print(
        f"Verified {len(chapters)} saved chapter cuts and retained one ordinary bifurcation hold."
    )


if __name__ == "__main__":
    main()
