"""Replay native s1233 AAA-negative stations and the independent label gate."""

import argparse
import json
import struct
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_aortic_screening import PINS
from build_study import AFFINE, SHAPE, unit, volume
from fit_abdomen import outer_contact_offsets
from geometry import LENS_RADIUS_MM, SECTOR_HALF_ANGLE_DEG, VOXEL_MM
from med_assets.artifacts import verify_bytes
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import find_contours
from verify_mesh_slicer import (
    contour_error,
    endpoint_error,
    line_landmark,
    loop_segments,
    sampled_segments,
)
from worked_slicer.compact import encoded

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
MANIFEST = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
WORKED = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
MATERIAL = {
    "file": "s1233-material.raw",
    "sha256": "34a125d0ebb58a2febb644480ebc8a9418bf12781c6616b1278acbf8218b43c6",
    "bytes": 28160225,
    "origin": [0, 0, 0],
    "shape": list(SHAPE),
    "offsetHu": -1024,
    "stepHu": 8,
}
ADAPTER = STUDY / "worked_slicer/pretrial_visits/aaa-indeterminate/acquisition.js"
SCREENING = "worked/sweeps/aortic-screening/sweep.js"
ORDINARY = "worked/tours/aaa/aaa-negative.scene.json"
AP = np.array([0.0, 1.0, 0.0])
FRAMES, SAVED = 29, 14
LIMIT = 1.5
HALF_FIELD, DEPTH = 86, 218
STATIONS = {
    "proximal-aorta": (12, "Proximal suprarenal aorta", "Proximal AP"),
    "mid-aorta": (30, "Mid aorta at the renal level", "Mid AP"),
    "distal-aorta": (48, "Distal infrarenal aorta", "Distal AP"),
}
ILIACS = {
    "right-iliac-short": ("iliac-right", "Right common iliac", 138, "Right iliac AP"),
    "left-iliac-short": ("iliac-left", "Left common iliac", 139, "Left iliac AP"),
}
LABELS = {
    "aorta": "aorta",
    "iliac-right": "iliac_artery_right",
    "iliac-left": "iliac_artery_left",
}
PARTS = {
    "aorta": (
        "aorta",
        "ultrasound-r01",
        "aorta-screening",
        "CT-labelled aorta",
        "lumen",
        "#c96351",
    ),
    "ivc": ("ivc_s1233", "screening-r01", "screening", "Inferior vena cava", None, "#789dc4"),
    "vertebrae": (
        "thoracolumbar_vertebrae_s1233",
        "r01",
        "vertebrae",
        "Thoracolumbar vertebrae",
        None,
        "#c5b58d",
    ),
    "torso": (
        "skin",
        "s1233-aortic-screening-fit-r01",
        "torso",
        "Fitted screening torso",
        None,
        "#d7aa8e",
    ),
    "iliac-right": (
        "iliac_arteries_s1233",
        "r01",
        "iliac-artery-right",
        "Right CT-labelled iliac",
        "lumen",
        "#d58164",
    ),
    "iliac-left": (
        "iliac_arteries_s1233",
        "r01",
        "iliac-artery-left",
        "Left CT-labelled iliac",
        "lumen",
        "#d58164",
    ),
}


def claim(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def route(release, player, name):
    raw = (player / name).read_bytes()
    return verify_bytes(raw, {"path": name, **release["routes"]["/ultrasound-player/" + name]})


def asset(part_id):
    model, revision, export, label, tissue, color = PARTS[part_id]
    path = REPO / "models" / model / "asset.record.json"
    record = json.loads(path.read_bytes())
    (selected,) = (row for row in record["revisions"] if row["revisionId"] == revision)
    (identity,) = (port for port in selected["exports"] if port["id"] == export)
    source = REPO / identity["path"]
    verify_bytes(source.read_bytes(), identity)
    return {
        "id": part_id,
        "label": label,
        "ref": {
            "asset": record["assetId"],
            "record": path.relative_to(REPO).as_posix(),
            "revision": revision,
            "export": export,
        },
        "file": f"{part_id}.mesh",
        "sha256": identity["sha256"],
        "bytes": identity["bytes"],
        "displayOnly": tissue is None,
        "tissue": tissue,
        "color": color,
        "opacity": 0.34 if part_id == "torso" else 0.75,
    }, source


def packed_triangles(path):
    raw = path.read_bytes()
    n, m = struct.unpack_from("<II", raw)
    return (
        np.frombuffer(raw, "<f4", 3 * n, 8).reshape(-1, 3).astype(float),
        np.frombuffer(raw, "<u4", 3 * m, 8 + 12 * n).reshape(-1, 3),
    )


def pose(target, normal, skin):
    # Project patient AP into the vessel's transverse plane before taking the AP chord.
    beam = -unit(AP - normal * (AP @ normal))
    width = unit(np.cross(beam, normal))
    if width[0] > 0:
        width = -width
    start = target - 350 * beam
    (distance,) = outer_contact_offsets(*skin, [start], [beam])
    contact = start + distance / VOXEL_MM * beam
    return {
        "contact": contact.tolist(),
        "width": width.tolist(),
        "beam": beam.tolist(),
        "fieldWidthMm": 2 * HALF_FIELD,
        "fieldDepthMm": DEPTH,
        "lensRadiusMm": LENS_RADIUS_MM,
        "sectorHalfAngleDeg": SECTOR_HALF_ANGLE_DEG,
    }


def trunk_geometry(frame):
    contact, width, beam = map(np.asarray, (frame["contact"], frame["width"], frame["beam"]))
    # The sealed screening sweep draws the midpoint of its raw-label chord at this position.
    pixel = np.asarray(frame["apSpan"]["endpointsPx"]).mean(axis=0)
    x, y = (pixel - [250, 12]) * max(0.41, DEPTH / 329)
    return contact + (width * x + beam * y) / VOXEL_MM, np.cross(width, beam)


def interpolate_frames(start, middle, end, values):
    indices = np.r_[np.linspace(start, middle, SAVED + 1), np.linspace(middle, end, SAVED + 1)[1:]]
    source = np.arange(len(values))
    rows = np.array(values).reshape(len(values), -1)
    return np.array([np.interp(indices, source, field) for field in rows.T]).T


def trunk_poses(track, station, skin):
    values = [trunk_geometry(row) for row in track]
    # At the distal stop, return superiorly inside the source track after the saved scan.
    start = station - 4
    end = station + 4 if station + 4 < len(track) else station - 2
    rows = interpolate_frames(start, station, end, values)
    return [pose(target, unit(normal), skin) for target, normal in rows.reshape(-1, 2, 3)]


def iliac_poses(points, station, skin):
    z_values = np.arange(station - 3, station + 4)
    centers = np.array([points[points[:, 2] == z].mean(axis=0) for z in z_values])
    drift = unit(np.polyfit(z_values, centers, 1)[0])
    rows = interpolate_frames(1, 3, 5, centers)
    return [pose(target, drift, skin) for target in rows]


def contact_receipt(poses, skin):
    residual = outer_contact_offsets(
        *skin, [row["contact"] for row in poses], [row["beam"] for row in poses]
    )
    if np.abs(residual).max() > 1e-4:
        raise ValueError("Registered probe contact detached from fitted skin")
    return float(np.abs(residual).max())


def mask_section(mask, frame):
    # Sample the original CT label in the saved pose before evaluating the governed mesh.
    pitch = 0.125
    lateral = np.arange(-HALF_FIELD - 1, HALF_FIELD + 1, pitch)
    depth = np.arange(-1, DEPTH + 1, pitch)
    x, y = np.meshgrid(lateral, depth)
    contact, width, beam = (np.asarray(frame[k]) for k in ("contact", "width", "beam"))
    source = (
        contact[:, None, None] + (width[:, None, None] * x + beam[:, None, None] * y) / VOXEL_MM
    )
    values = map_coordinates(mask, source, order=1, output=np.float32, prefilter=False)
    loops = [row[:, ::-1] * pitch + [lateral[0], depth[0]] for row in find_contours(values, 0.5)]
    if not loops:
        raise ValueError("Native label is absent from the saved scan plane")
    points = np.concatenate(loops)
    at, endpoints = line_landmark(values, (lateral, depth, source), "depth", (None, None))
    return points, at, endpoints


def in_sector(points):
    x, depth = np.asarray(points).T
    radial = np.hypot(x, depth + LENS_RADIUS_MM) - LENS_RADIUS_MM
    angle = np.abs(np.arctan2(x, depth + LENS_RADIUS_MM))
    return bool(
        ((radial >= 0) & (radial <= DEPTH) & (angle <= np.deg2rad(SECTOR_HALF_ANGLE_DEG))).all()
    )


def chapter(key, title, observation, image, poses, part, label, mask):
    reference, at, endpoints = mask_section(mask, poses[SAVED])
    if not in_sector(reference):
        raise ValueError(f"Native label contour exceeds the saved scan sector: {key}")
    return {
        "id": key,
        "title": title,
        "observation": observation,
        "viewImage": image,
        "acquisition": "runtime-slicer",
        "frames": FRAMES,
        "evidenceFrame": SAVED,
        "stepMm": 0,
        "parts": [part, "ivc", "vertebrae", "torso"]
        if part == "aorta"
        else [part, "vertebrae", "torso"],
        "requiredParts": [part],
        "marks": [{"id": "ap", "label": label, "axis": "depth", "atMm": at, "part": part}],
        "exceptions": [],
        "pose": poses[SAVED],
        "poseTimeline": {
            "fields": ["contact", "width", "beam"],
            "rows": [[row["contact"], row["width"], row["beam"]] for row in poses],
        },
    }, (reference, endpoints)


def verify_chapters(chapters, references, paths, stages, output):
    request = {
        "mmPerUnit": VOXEL_MM,
        "meshes": [
            {
                "id": part_id,
                "path": str(paths[part_id]),
                "sha256": claim(paths[part_id].read_bytes())["sha256"],
            }
            for part_id in LABELS
        ],
        "chapters": [
            {
                "id": row["id"],
                "pose": row["pose"],
                "marks": row["marks"],
                "parts": row["requiredParts"],
            }
            for row in chapters
        ],
    }
    request_path = output / "runtime-cuts-request.json"
    request_path.write_bytes(encoded(request))
    cuts = json.loads(
        subprocess.check_output(
            ["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(request_path)], cwd=REPO
        )
    )
    accuracy = {}
    caliper_references = {}
    for row in chapters:
        key = row["id"]
        (part,) = row["requiredParts"]
        actual = cuts[key]
        reference, endpoints = references[key]
        cut = actual["sections"][part]
        points = sampled_segments(loop_segments(cut.get("loops", [])), row["pose"])
        contour = contour_error(reference, points, LIMIT)
        caliper = endpoint_error(endpoints, actual["calipers"]["ap"], LIMIT, row["pose"])
        caliper_references[key] = {
            "ap": {"endpointsMm": endpoints, "lengthMm": caliper["referenceLengthMm"]}
        }
        accuracy[key] = {
            **stages[key],
            "contours": {part: contour},
            "calipers": {"ap": caliper},
            "pass": bool(contour["pass"] and caliper["pass"] and len(points) and in_sector(points)),
        }
    return {
        "pass": all(row["pass"] for row in accuracy.values()),
        "limitMm": LIMIT,
        "chapters": accuracy,
        "calipers": caliper_references,
        "cuts": cuts,
    }


def continuity(points):
    aorta = points["aorta"]
    tree = cKDTree(aorta)
    branches = {}
    for part in ("iliac-right", "iliac-left"):
        branch = points[part]
        distances, neighbors = tree.query(branch)
        closest = int(distances.argmin())
        branch_end, aorta_end = int(branch[:, 2].max()), int(aorta[:, 2].min())
        missing = list(range(branch_end + 1, aorta_end))
        if not missing:
            raise ValueError("Source separation changed. Reassess native bifurcation coverage.")
        branches[part] = {
            "superiorIliacOccupiedZ": branch_end,
            "inferiorAortaOccupiedZ": aorta_end,
            "unlabeledAxialSlices": missing,
            "nearestLabelSampleCentersMm": float(distances[closest] * VOXEL_MM),
            "nearestIliacVoxel": branch[closest].tolist(),
            "nearestAortaVoxel": aorta[neighbors[closest]].tolist(),
        }
    return {
        "continuousBifurcation": False,
        "method": "Pinned native label occupancy on the s1233 CT grid",
        "branches": branches,
    }


def write_visit(case, chapters, parts, accuracy, output):
    measures = {}
    for row in chapters:
        key = row["id"]
        caliper = accuracy["cuts"][key]["calipers"]["ap"]
        measures[key] = caliper["lengthMm"]
        row["measurement"] = f"{row['marks'][0]['label']} {measures[key]:.1f} mm"
    largest = max(measures[key] for key in STATIONS)
    case.update(
        summary="Compare the three native aortic levels and the separately labeled proximal iliac sections.",
        impression=(
            f"Negative modeled aortic findings at the three sampled levels. Largest saved segmented AP "
            f"span {largest:.1f} mm. Continuity through the bifurcation is unverified in this source."
        ),
        limitations=(
            "The registered frames use the native s1233 CT labels and fitted screening torso. "
            "Calipers follow segmentation boundaries. The bifurcation stays on ordinary schematic playback."
        ),
    )
    case["views"] = [
        dict(
            row,
            caption="The retained schematic shows the original teaching exercise. Select a registered "
            "chapter for the native label contour and saved measurement.",
        )
        for row in case["views"]
    ]
    case["workedSlicer"] = {
        "coordinates": {
            "rasMmFromVoxel": AFFINE.tolist(),
            "shape": list(SHAPE),
            "voxelMm": VOXEL_MM,
        },
        "runtimeSource": "s1233-registered-aaa",
        "mediaRoot": "wave5c-aaa-negative/",
        "material": MATERIAL,
        "parts": parts,
        "chapters": chapters,
        "reportSummary": {
            "requires": list(STATIONS),
            "unavailable": "The saved negative aortic summary is unavailable while a required "
            "aortic measurement is unavailable.",
        },
    }
    evidence = {
        key: {"path": f"aaa-negative/{name}", **claim((output / name).read_bytes())}
        for key, name in {
            "nativeAccuracy": "native-accuracy.json",
            "nativeContinuity": "native-continuity.json",
            "sourcePins": "source-pins.json",
        }.items()
    }
    return {
        "version": 2,
        "owner": "vascular",
        "familyTitle": "Abdominal aortic aneurysm",
        "standaloneSweep": "aortic-screening",
        "baselineManifest": MANIFEST,
        "workedReceiptSha256": WORKED,
        "record": case,
        "approvedExceptions": {},
        "proposedExceptions": [],
        "adapter": {"source": ADAPTER.relative_to(REPO).as_posix(), **claim(ADAPTER.read_bytes())},
        "heldChapters": {
            "iliac-bifurcation": {
                "reason": "The native s1233 labels show separate arterial segments. Continuous bifurcation is unverified.",
                "evidence": "nativeContinuity",
                "reopen": "Obtain independently verified continuous s1233 junction labels or same-case source-traced "
                "geometry with bilateral joins. Pass contour, contact and saved-frame playback checks at the split.",
            }
        },
        "media": {
            MATERIAL["file"]: {
                "path": f"aaa-negative/{MATERIAL['file']}",
                **claim((output / MATERIAL["file"]).read_bytes()),
            }
        },
        "evidence": evidence,
        "verification": {
            "accuracy": "nativeAccuracy",
            "missingMesh": [
                {"affected": "proximal-aorta", "healthy": "right-iliac-short", "part": "aorta"},
                {
                    "affected": "right-iliac-short",
                    "healthy": "left-iliac-short",
                    "part": "iliac-right",
                },
                {"affected": "left-iliac-short", "healthy": "distal-aorta", "part": "iliac-left"},
            ],
        },
    }


def build(manifest, player, source_case, output):
    release_raw = manifest.read_bytes()
    if sha256(release_raw).hexdigest() != MANIFEST:
        raise ValueError("Expected the frozen Wave 5B packed manifest")
    release = json.loads(release_raw)
    raw_track = route(release, player, SCREENING)
    track = json.loads(raw_track.decode().strip().removeprefix("const sweep = ").removesuffix(";"))
    ordinary = route(release, player, ORDINARY)
    parts_and_paths = {part_id: asset(part_id) for part_id in PARTS}
    parts = [row for row, _ in parts_and_paths.values()]
    paths = {part_id: path for part_id, (_, path) in parts_and_paths.items()}
    skin = packed_triangles(paths["torso"])
    masks = {
        part_id: volume(source_case / "segmentations" / f"{name}.nii.gz", PINS[name], "u1")
        for part_id, name in LABELS.items()
    }
    points = {part_id: np.argwhere(mask) for part_id, mask in masks.items()}

    chapters, references, stages = [], {}, {}
    for key, (source, title, label) in STATIONS.items():
        poses = trunk_poses(track, source, skin)
        row, reference = chapter(
            key,
            title,
            "Measure the AP span across the native aortic label anterior to the vertebral landmark.",
            "aaa-negative-stations.svg",
            poses,
            "aorta",
            label,
            masks["aorta"],
        )
        chapters.append(row)
        references[key] = reference
        stages[key] = {
            "savedFrame": SAVED,
            "standaloneSourceFrame": source,
            "maxFitContactResidualMm": contact_receipt(poses, skin),
        }
    for key, (part, title, station, label) in ILIACS.items():
        poses = iliac_poses(points[part], station, skin)
        row, reference = chapter(
            key,
            f"{title} · transverse",
            "Measure the AP span across the separately labeled proximal iliac segment.",
            "aaa-negative-split.svg",
            poses,
            part,
            label,
            masks[part],
        )
        chapters.append(row)
        references[key] = reference
        stages[key] = {
            "savedFrame": SAVED,
            "sourceCenterlineSlice": station,
            "maxFitContactResidualMm": contact_receipt(poses, skin),
        }
    if {row["id"] for row in chapters} | {"iliac-bifurcation"} != set(json.loads(ordinary)):
        raise ValueError("Native candidate does not cover the frozen six-chapter visit")

    material_route = f"worked/cases/organs/abdomen-s1233/{MATERIAL['file']}"
    raw_material = verify_bytes(
        route(release, player, material_route), {"path": material_route, **MATERIAL}
    )
    (output / MATERIAL["file"]).write_bytes(raw_material)
    source_pins = {
        "case": "TotalSegmentator s1233",
        "manifestSha256": MANIFEST,
        "workedReceiptSha256": WORKED,
        "affine": AFFINE.tolist(),
        "maskSha256": {name: PINS[name] for name in LABELS.values()},
        "sealedRoutes": {
            SCREENING: claim(raw_track),
            ORDINARY: claim(ordinary),
            material_route: claim(raw_material),
        },
    }
    (output / "source-pins.json").write_bytes(encoded(source_pins))
    (output / "native-continuity.json").write_bytes(encoded(continuity(points)))
    accuracy = verify_chapters(chapters, references, paths, stages, output)
    (output / "native-accuracy.json").write_bytes(encoded(accuracy))
    if not accuracy["pass"]:
        raise ValueError("AAA-negative native contour or endpoint gate failed")
    (case,) = (
        row
        for row in json.loads((STUDY / "cases/vascular/cases.json").read_bytes())
        if row["id"] == "aaa-negative"
    )
    declaration = write_visit(case, chapters, parts, accuracy, output)
    (output / "visit.json").write_bytes(encoded(declaration))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("player", type=Path)
    parser.add_argument("s1233_case", type=Path)
    parser.add_argument("output", type=Path, help="Fresh local directory named aaa-negative")
    args = parser.parse_args()
    if args.output.name != "aaa-negative":
        parser.error("Choose a fresh local directory named aaa-negative")
    args.output.mkdir(parents=True)
    build(args.manifest, args.player, args.s1233_case, args.output)


if __name__ == "__main__":
    main()
