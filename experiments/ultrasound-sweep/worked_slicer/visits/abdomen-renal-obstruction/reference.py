"""Rebuild the registered renal/bladder acquisition and its independent cuts."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import os
import re
import subprocess
from hashlib import file_digest
from html import unescape
from pathlib import Path

import numpy as np
from build_abdomen import axes, contact_point, poses
from build_study import body_surface, volume
from delivery import decode_mesh
from scipy import ndimage
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error, endpoint_error, loop_segments, sampled_segments

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
VISIT = "abdomen-renal-obstruction"
BASE = "e4d2b3236c8d852bf07942a893ff6adcd6ef882ae41aba7ccab7a4db108beb49"
DEFAULT_CASE = REPO.parent / "tb3/runs/br004-v1/source/s1233"
FRAME = 12
SHARED = "abdomen-s1233/"
PITCH_MM = 0.20
CT_LIMIT_MM = 1.5
AUTHORED_LIMIT_MM = 0.5
PELVIC_MASKS = {
    "hip_left": "64a7b1c1d45843368880e93f31c433b8a8db9cd80537b791bb96be9eee1d407a",
    "hip_right": "b8d8b82662e5330517e30fd858eb95964611af0e927b362fca34dabd439d9beb",
    "sacrum": "d18f37e0832dedd094fba83b6313a5d6f42e78d0107e5d860f3a30dda258cf08",
}

# One file per exact export. Chapter selections keep the two pelvic states exclusive.
PARTS = {
    "right-kidney": (
        "renal_obstruction_s1233",
        "renal-r01",
        "kidney-cortex-shell",
        "kidney-right.mesh",
        "Right renal exterior",
        "#c47a66",
        "renal-parenchyma",
        0.52,
    ),
    "right-collecting": (
        "renal_obstruction_s1233",
        "renal-r01",
        "dilated-collecting-system",
        "renal-collecting-system.mesh",
        "Dilated collecting system",
        "#74b8ed",
        "fluid",
        1,
    ),
    "left-kidney": (
        "kidney_left_s1233",
        "r01",
        "kidney-left",
        "kidney-left.mesh",
        "Left renal exterior",
        "#c78872",
        "renal-parenchyma",
        0.70,
    ),
    "bladder-prevoid": (
        "renal_obstruction_s1233",
        "bladder-r01",
        "bladder-prevoid",
        "bladder-prevoid.mesh",
        "Prevoid bladder lumen",
        "#82c7ee",
        "fluid",
        0.65,
    ),
    "bladder-postvoid": (
        "renal_obstruction_s1233",
        "bladder-r01",
        "bladder-postvoid",
        "bladder-postvoid.mesh",
        "Postvoid bladder lumen",
        "#82c7ee",
        "fluid",
        0.65,
    ),
    "right-torso": (
        "skin",
        "s1233-kidney-right-fit-r01",
        "torso",
        "renal-right-torso.mesh",
        "Right flank fitted exterior",
        "#bc8c75",
        None,
        0.30,
    ),
    "left-torso": (
        "skin",
        "s1233-kidney-left-fit-r01",
        "torso",
        "renal-left-torso.mesh",
        "Left flank fitted exterior",
        "#bc8c75",
        None,
        0.30,
    ),
}
CHAPTERS = {
    "renal-right-hydro": ("right-kidney", "right-collecting", "right-torso"),
    "renal-right-hydro-trans": ("right-kidney", "right-collecting", "right-torso"),
    "abd-left-kidney": ("left-kidney", "left-torso"),
    "abd-left-kidney-trans": ("left-kidney", "left-torso"),
    "renal-bladder": ("bladder-prevoid",),
    "renal-bladder-sagittal": ("bladder-prevoid",),
    "bladder-postvoid": ("bladder-postvoid",),
    "renal-right-postvoid": ("right-kidney", "right-collecting", "right-torso"),
}
OBSERVATIONS = {
    "renal-right-hydro": (
        "Follow the branching fluid space from the dilated pelvis into the calyces. "
        "Trace the exterior poles for orientation. The source plane crosses the medial recess."
    ),
    "renal-right-hydro-trans": "Locate the dilated pelvis and calyceal branches inside the right renal exterior.",
    "abd-left-kidney": "Trace both poles along the longest continuous chord in this registered section.",
    "abd-left-kidney-trans": (
        "Compare the native opposite-side renal outline and central echoes with the modeled right collecting system."
    ),
    "renal-bladder": "Survey the modeled prevoid fluid boundary in transverse section.",
    "renal-bladder-sagittal": (
        "Identify the visible prevoid fluid space in grayscale. Use the tissue overlay and 3D pose to "
        "trace the registered envelope from dome to neck. The neck and posterior edge are indistinct in grayscale."
    ),
    "bladder-postvoid": "Compare the smaller modeled postvoid lumen with the prevoid view at the same physical scale.",
    "renal-right-postvoid": (
        "The dilation persists after voiding. Compare the same registered renal plane and the same "
        "authored collecting system with the prevoid view."
    ),
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def encoded(value):
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()


def claim(path, relative):
    return {
        "path": relative,
        "sha256": digest(path),
        "bytes": path.stat().st_size,
        "bundle": "batch",
    }


def source_volume(root, frozen, filename, dtype="u1"):
    coordinates = frozen["coordinateSystem"]
    return volume(
        root / filename,
        frozen["volumes"][filename],
        dtype,
        tuple(coordinates["shape"]),
        np.array(coordinates["rasMmFromVoxel"]),
    )


def inputs(frozen):
    source = Path(os.environ.get("S1233_CASE", DEFAULT_CASE))
    ct = source_volume(source, frozen, "ct.nii.gz", "<i2")
    shell = body_surface(ct)[0]
    masks = {
        side: source_volume(source, frozen, f"segmentations/kidney_{side}.nii.gz")
        for side in ("right", "left")
    }
    bladder = source_volume(source, frozen, "segmentations/urinary_bladder.nii.gz")
    # The inferior label cap supplies one reproducible common neck anchor.
    first = np.flatnonzero(bladder.any(axis=(0, 1)))[0]
    neck = np.r_[np.argwhere(bladder[:, :, first]).mean(0), first - 0.5]
    return ct, shell, masks, neck


def export_for(identifier):
    model, revision, key, *_ = PARTS[identifier]
    package = Path("models") / model / "asset.record.json"
    record = load_recipe_asset(REPO / package)
    version = next(row for row in record["revisions"] if row["revisionId"] == revision)
    export = next(row for row in version["exports"] if row["id"] == key)
    return {
        "asset": record["assetId"],
        "revision": revision,
        "export": key,
        "record": str(package),
    }, export


def placement(neck, scale):
    matrix = np.eye(4)
    matrix[:3, :3] /= scale
    matrix[:3, 3] = neck
    return matrix.tolist()


def part_for(identifier, neck, scale):
    ref, export = export_for(identifier)
    _, _, _, path, label, color, tissue, opacity = PARTS[identifier]
    part = dict(
        id=identifier,
        label=label,
        file=path,
        ref=ref,
        sha256=export["sha256"],
        bytes=export["bytes"],
        displayOnly=tissue is None,
        color=color,
        tissue=tissue,
        opacity=opacity,
    )
    if identifier.startswith("bladder-"):
        part["meshToVoxel"] = placement(neck, scale)
    return part


def acquisition_poses(shell, neck):
    result = {}
    for side, long, short in [
        ("right", "renal-right-hydro", "renal-right-hydro-trans"),
        ("left", "abd-left-kidney", "abd-left-kidney-trans"),
    ]:
        sweep = list(poses(f"kidney-{side}", shell))
        for id_, frame in ((long, 12), (short, 48)):
            pose = sweep[frame]
            result[id_] = {**pose, "fieldWidthMm": 140, "fieldDepthMm": 146, "probeWidthMm": 54}
    result["renal-right-postvoid"] = result["renal-right-hydro"]
    for id_, y, z, marker in [
        ("renal-bladder", 136, 69, [1, 0, 0]),
        ("renal-bladder-sagittal", 135, 68, [0, 0, 1]),
        ("bladder-postvoid", 127, 51, [0, 0, 1]),
    ]:
        width, _, beam = axes([0, 1, 0], marker).T
        contact = contact_point(np.array([neck[0], y, z]), beam, shell)
        result[id_] = {
            "contact": contact.tolist(),
            "width": width.tolist(),
            "beam": beam.tolist(),
            "fieldWidthMm": 132,
            "fieldDepthMm": 174,
            "probeWidthMm": 54,
        }
    return result


def baseline_chapters(portable):
    source = (portable / f"worked/tours/abdomen/{VISIT}.html").read_text()
    source = re.split(
        r'<section class="chapter" id="([^"]+)" hidden\s+data-view-image="([^"]+)"'
        r' data-evidence-frame="12">',
        source,
    )
    result = {}
    for id_, image, body in zip(source[1::3], source[2::3], source[3::3], strict=True):
        title = unescape(re.search(r"<h2>([^<]+)</h2>", body)[1])
        record = {"title": title, "viewImage": image}
        scene = re.search(
            r'class="ct-exemplar pathology-exemplar"><summary>[^<]+</summary><p>([^<]+)</p>'
            r"<iframe[^>]+scene=([0-9a-f]{64})",
            body,
        )
        if scene:
            record["pathology"] = {"observation": unescape(scene[1]), "sceneSha256": scene[2]}
        result[id_] = record
    if set(result) != {*CHAPTERS, "bladder-uvj"}:
        raise ValueError("Unexpected shipped renal chapter inventory")
    return result


def coordinates_2d(pose, x, y, spacing):
    w = np.asarray(pose["width"])
    b = np.asarray(pose["beam"])
    return (
        np.asarray(pose["contact"]).reshape(3, 1, 1)
        + (w.reshape(3, 1, 1) * x + b.reshape(3, 1, 1) * y) / spacing
    )


def ct_contour_and_chord(mask, pose, spacing, *, measured=False):
    half = pose["fieldWidthMm"] / 2
    x, y = np.meshgrid(
        np.arange(-half - 2, half + 2, PITCH_MM),
        np.arange(-2, pose["fieldDepthMm"] + 2, PITCH_MM),
    )
    coordinates = coordinates_2d(pose, x, y, spacing)
    values = ndimage.map_coordinates(
        mask, coordinates, order=1, prefilter=False, output=np.float32, mode="constant"
    )
    contour = np.concatenate(
        [
            np.column_stack([x[0, 0] + PITCH_MM * line[:, 1], y[0, 0] + PITCH_MM * line[:, 0]])
            for line in find_contours(values, 0.5)
        ]
    )
    if not measured:
        return contour, None
    lanes = []
    for depth, row in zip(y[:, 0], values, strict=True):
        edges = np.flatnonzero(np.diff(row >= 0.5, prepend=False, append=False))
        for start, stop in zip(edges[::2], edges[1::2], strict=True):
            if start > 0 and stop < len(row):
                lo = x[0, start - 1] + PITCH_MM * (0.5 - row[start - 1]) / (
                    row[start] - row[start - 1]
                )
                hi = x[0, stop - 1] + PITCH_MM * (0.5 - row[stop - 1]) / (row[stop] - row[stop - 1])
                lanes.append((hi - lo, depth))
    # Re-open the best native chord at finer pitch so both endpoints are independently resolved.
    depth = round(max(lanes)[1], 4)
    x = np.arange(-half, half + 0.001, 0.025)
    points = coordinates_2d(pose, x[None, :], np.full((1, len(x)), depth), spacing)[:, 0]
    values = ndimage.map_coordinates(mask, points, order=1, prefilter=False, output=np.float32)
    edges = np.flatnonzero(np.diff(values >= 0.5, prepend=False, append=False))
    if len(edges) != 2 or edges[0] == 0 or edges[1] == len(x):
        raise ValueError("Native left renal chord is split or clipped")
    start, stop = edges
    lo = x[start - 1] + 0.025 * (0.5 - values[start - 1]) / (values[start] - values[start - 1])
    hi = x[stop - 1] + 0.025 * (0.5 - values[stop - 1]) / (values[stop] - values[stop - 1])
    return contour, [[float(lo), depth], [float(hi), depth]]


def read_parts(config):
    request = []
    surfaces = {}
    for part in config["parts"]:
        ref, export = export_for(part["id"])
        payload = REPO / export["path"]
        if (
            part["ref"] != ref
            or part["sha256"] != export["sha256"]
            or digest(payload) != export["sha256"]
            or payload.stat().st_size != export["bytes"]
        ):
            raise ValueError(f"Unexpected exact port for {part['id']}")
        vertices, faces = decode_mesh(payload.read_bytes(), payload)
        transform = part.get("meshToVoxel")
        if transform is not None:
            affine = np.array(transform)
            vertices = (np.einsum("ij,kj->ki", affine[:3, :3], vertices) + affine[:3, 3]).astype(
                np.float32
            )
        mesh = Trimesh(vertices=vertices, faces=faces, process=False)
        if not part["displayOnly"] and not (
            mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
        ):
            raise ValueError(f"Cannot section an open or inverted export: {part['id']}")
        surfaces[part["id"]] = mesh
        if not part["displayOnly"]:
            row = {"id": part["id"], "path": export["path"], "sha256": export["sha256"]}
            if transform is not None:
                row["meshToVoxel"] = transform
            request.append(row)
    return request, surfaces


def section_segments(surface, pose, spacing):
    contact, width, beam = (np.asarray(pose[key]) for key in ("contact", "width", "beam"))
    segments = mesh_plane(surface, np.cross(width, beam), contact)
    return (segments - contact) @ np.array([width, beam]).T * spacing


def clearance_witness(surface, pose, spacing, ct):
    section = section_segments(surface, pose, spacing).reshape(-1, 2)
    width, depth = section.T
    margin = min(
        pose["fieldWidthMm"] / 2 - abs(width).max(), depth.min(), pose["fieldDepthMm"] - depth.max()
    )
    # Read anterior rays against the native CT, regardless of the authored lumen.
    # Exclude the two lateral edge bands where a ray can pass alongside the shape.
    anterior_peaks = []
    for x in np.linspace(np.quantile(width, 0.25), np.quantile(width, 0.75), 9):
        stop = depth[np.argmin(abs(width - x))]
        levels = np.arange(4, stop - 1, 0.5)
        xyz = coordinates_2d(pose, np.full((1, len(levels)), x), levels[None], spacing)[:, 0]
        peakh = ndimage.map_coordinates(ct, xyz, order=1, prefilter=False, output=np.float32).max()
        anterior_peaks.append(float(peakh))
    if margin < 1 or max(anterior_peaks) > 250:
        raise ValueError(
            "The registered bladder section is clipped or crosses a dense anterior interface"
        )
    return {
        "fieldMarginMm": float(margin),
        "anteriorRayPeakHu": anterior_peaks,
        "sectionBoundsMm": [section.min(0).tolist(), section.max(0).tolist()],
    }


def pelvic_overlap(frozen, surfaces):
    source = Path(os.environ.get("S1233_CASE", DEFAULT_CASE))
    grid = frozen["coordinateSystem"]
    samples = {
        key: np.concatenate((mesh.vertices, mesh.triangles_center)).T
        for key, mesh in surfaces.items()
        if key.startswith("bladder-")
    }
    report = {}
    for label, sha in PELVIC_MASKS.items():
        mask = volume(
            source / f"segmentations/{label}.nii.gz",
            sha,
            "u1",
            tuple(grid["shape"]),
            np.array(grid["rasMmFromVoxel"]),
        )
        peaks = {
            key: float(
                ndimage.map_coordinates(
                    mask, points, order=1, prefilter=False, output=np.float32
                ).max()
            )
            for key, points in samples.items()
        }
        if any(value >= 0.5 for value in peaks.values()):
            raise ValueError(f"Rigid bladder registration overlaps the native {label} label")
        report[label] = {"sourceSha256": sha, "maximumLabelSamples": peaks}
    return report


def compare_chapter(chapter, runtime, masks, surfaces, spacing, ct):
    chapter_id, pose = chapter["id"], chapter["pose"]
    expected = {"contours": {}, "calipers": {}}
    checks = {}
    bladder_witness = None
    for key, section in runtime["sections"].items():
        is_ct = key.endswith("-kidney")
        limit = CT_LIMIT_MM if is_ct else AUTHORED_LIMIT_MM
        if is_ct:
            points, endpoints = ct_contour_and_chord(
                masks[key.split("-")[0]], pose, spacing, measured=bool(chapter["marks"])
            )
        else:
            points = sampled_segments(section_segments(surfaces[key], pose, spacing), pose)
            endpoints = None
        if key.startswith("bladder-"):
            bladder_witness = clearance_witness(surfaces[key], pose, spacing, ct)
        candidate = sampled_segments(loop_segments(section.get("loops", [])), pose)
        score = contour_error(points, candidate, limit)
        if (
            section["status"] != "section"
            or not len(points)
            or not score["pass"]
            or (not is_ct and score["maxMm"] > limit)
        ):
            raise ValueError(f"Contour gate failed for {chapter_id}/{key}: {score}")
        expected["contours"][key] = points.tolist()
        checks[key] = {"limitMm": limit, **score}
        for mark in (mark for mark in chapter["marks"] if mark["part"] == key):
            mark_id = mark["id"]
            if endpoints is None or mark["atMm"] != endpoints[0][1]:
                raise ValueError(f"Caliper line differs from the native landmark: {mark_id}")
            expected["calipers"][mark_id] = endpoints
            verdict = endpoint_error(endpoints, runtime["calipers"][mark_id], limit, pose)
            if not verdict["pass"]:
                raise ValueError(f"Endpoint gate failed: {mark_id} {verdict}")
            checks[mark_id] = {"limitMm": limit, **verdict}
    return expected, {"accuracy": checks, "bladderVisibility": bladder_witness}


def evaluate(visit, frozen, data, output):
    ct, shell, masks, neck = data
    config = visit["record"]["workedSlicer"]
    spacing = frozen["coordinateSystem"]["voxelMm"]
    if (
        config["coordinates"] != frozen["coordinateSystem"]
        or config["material"] != frozen["material"]
        or config["mediaRoot"] != SHARED
    ):
        raise ValueError("The renal acquisition must use the frozen s1233 frame and material")
    chapters = config["chapters"]
    if [c["id"] for c in chapters] != list(CHAPTERS):
        raise ValueError("Unexpected registered chapter membership or order")
    expected_poses = acquisition_poses(shell, neck)
    mesh_request, surfaces = read_parts(config)
    for part in config["parts"]:
        if part["id"].startswith("bladder-") and part.get("meshToVoxel") != placement(
            neck, spacing
        ):
            raise ValueError("Both bladder states must use the same pinned neck registration")
    query = []
    for chapter in chapters:
        id_ = chapter["id"]
        if (
            chapter["parts"] != list(CHAPTERS[id_])
            or chapter["pose"] != expected_poses[id_]
            or chapter["evidenceFrame"] != FRAME
        ):
            raise ValueError(f"Saved part, pose or frame drift: {id_}")
        query.append(
            {
                "id": id_,
                "pose": chapter["pose"],
                "marks": chapter["marks"],
                "parts": [key for key in chapter["parts"] if not key.endswith("-torso")],
            }
        )
    output.mkdir(parents=True, exist_ok=True)
    request_path = output / "renal-runtime-request.json"
    request_path.write_bytes(
        encoded({"mmPerUnit": spacing, "meshes": mesh_request, "chapters": query})
    )
    cuts = json.loads(
        subprocess.check_output(["node", STUDY / "mesh-slicer-cuts.mjs", request_path], cwd=REPO)
    )
    references = {}
    checks = {}
    for chapter in chapters:
        id_ = chapter["id"]
        references[id_], checks[id_] = compare_chapter(
            chapter, cuts[id_], masks, surfaces, spacing, ct
        )
    if cuts["renal-right-hydro"] != cuts["renal-right-postvoid"]:
        raise ValueError("Prevoid and postvoid renal cuts do not match exactly")
    state_volumes = {
        id_: float(surfaces[id_].volume * spacing**3)
        for id_ in ("bladder-prevoid", "bladder-postvoid")
    }
    if state_volumes["bladder-prevoid"] <= 5 * state_volumes["bladder-postvoid"]:
        raise ValueError("The authored prevoid and postvoid states are not visibly distinct")
    reference = {"neckVoxel": neck.tolist(), "poses": expected_poses, "cuts": references}
    return (
        cuts,
        reference,
        {
            "chapters": checks,
            "authoredMeshVolumesMm3": state_volumes,
            "pelvicOverlap": pelvic_overlap(frozen, surfaces),
        },
    )


def run_gate(visit, frozen_path, reference_path, output):
    frozen = json.loads(frozen_path.read_bytes())
    cuts, reference, report = evaluate(visit, frozen, inputs(frozen), output)
    raw = encoded(reference)
    (output / "renal-reference.json").write_bytes(raw)
    if raw != reference_path.read_bytes():
        raise ValueError("Independent renal reference did not reproduce the pinned bytes")
    (output / "abdomen-accuracy.json").write_bytes(
        encoded(
            {
                "pass": True,
                "referenceSha256": digest(reference_path),
                **report,
            }
        )
    )
    return {"cuts": cuts}


def assemble_declaration(frozen_path, portable, bundle):
    frozen = json.loads(frozen_path.read_bytes())
    ct, shell, masks, neck = inputs(frozen)
    spacing = frozen["coordinateSystem"]["voxelMm"]
    native = acquisition_poses(shell, neck)
    retained = baseline_chapters(portable)
    record = next(
        case
        for case in json.loads((STUDY / "cases/organs/cases.json").read_bytes())
        if case["id"] == VISIT
    )
    record["impression"] = (
        "Right hydronephrosis persists after voiding. The original worked case describes preserved cortical "
        "thickness and no visualized obstructing calculus. The registered views show the renal exterior "
        "and modeled collecting space. The level and cause of the dilatation remain undetermined."
    )
    record["limitations"] += (
        " The registered kidney exterior shows pole landmarks. Cortical thickness remains a finding of the "
        "original worked case. A continuous right pole-to-pole caliper and identification of both "
        "ureterovesical junctions remain held. Bladder volumes, wall thickness and residual volume are unavailable."
    )
    sagittal = retained["renal-bladder-sagittal"]
    sagittal["pathology"]["observation"] = (
        "Follow the authored prevoid bladder from dome to neck in profile. The registered scan shows "
        "the visible fluid space. Its grayscale attenuation limits posterior wall assessment."
    )
    sagittal_view = next(view for view in record["views"] if view["image"] == sagittal["viewImage"])
    sagittal_view["caption"] = (
        "The original schematic shows the bladder in profile. The registered grayscale view shows visible fluid. "
        "Use the tissue overlay or 3D pose to follow the envelope from dome to neck. Posterior wall assessment remains held."
    )
    rows = []
    for id_, keys in CHAPTERS.items():
        row = dict(
            id=id_,
            **retained[id_],
            acquisition="runtime-slicer",
            frames=25,
            evidenceFrame=FRAME,
            pose=native[id_],
            parts=list(keys),
            stepMm=0.12,
            exceptions=[],
            marks=[],
            measurement="",
            observation=OBSERVATIONS[id_],
        )
        if id_ in ("renal-right-hydro", "renal-right-postvoid"):
            row["measurement"] = "Continuous pole-to-pole caliper unavailable"
        if id_ == "abd-left-kidney":
            _, endpoints = ct_contour_and_chord(masks["left"], native[id_], spacing, measured=True)
            row["marks"] = [
                {
                    "id": "left-renal-length",
                    "label": "Continuous long-axis chord",
                    "axis": "width",
                    "atMm": endpoints[0][1],
                    "part": "left-kidney",
                }
            ]
        rows.append(row)
    material = frozen["material"]
    record["workedSlicer"] = {
        "coordinates": frozen["coordinateSystem"],
        "material": material,
        "parts": [part_for(key, neck, spacing) for key in PARTS],
        "chapters": rows,
        "runtimeSource": "runtime-s1233",
        "mediaRoot": SHARED,
    }
    visit = {
        "version": 1,
        "owner": "organs",
        "familyTitle": "Abdomen and urinary tract",
        "standaloneSweep": "kidney-right",
        "baselineManifest": BASE,
        "workedReceiptSha256": digest(STUDY / "gallery-worked/receipt.json"),
        "record": record,
        "approvedExceptions": {},
        "heldChapters": {
            "bladder-uvj": {
                "reason": "The two modeled envelopes preserve a common bladder neck. The source geometry does not provide "
                "bilateral ureter insertions or junction cuts. Preserve the sealed schematic for this task.",
                "evidence": "experiments/ultrasound-sweep/worked_slicer/visits/abdomen-renal-obstruction/README.md",
            }
        },
        "evidence": {"freeze": claim(frozen_path, "common/frozen-s1233.json")},
        "media": {
            material["file"]: {
                "path": "common/s1233-material.raw",
                "bundle": "batch",
                "sha256": material["sha256"],
                "bytes": material["bytes"],
            }
        },
        "verification": {
            "abdomenReference": "renalReferences",
            "missingMesh": [
                {
                    "mesh": "kidney-left.mesh",
                    "affected": "abd-left-kidney",
                    "healthy": "renal-right-hydro-trans",
                }
            ],
        },
    }
    output = bundle / "renal"
    cuts, reference, report = evaluate(visit, frozen, (ct, shell, masks, neck), output)
    reference_path = output / "renal-reference.json"
    reference_path.write_bytes(encoded(reference))
    visit["evidence"]["renalReferences"] = claim(reference_path, "renal/renal-reference.json")
    for chapter in rows:
        caliber = cuts[chapter["id"]]["calipers"].get("left-renal-length")
        if caliber:
            chapter["measurement"] = f"Continuous long-axis chord {caliber['lengthMm']:.1f} mm"
        if chapter["measurement"]:
            reading = next(
                view for view in record["views"] if view["image"] == chapter["viewImage"]
            )
            reading["caption"] += (
                f" The plate retains its schematic {reading['measurement']} reading."
            )
            reading["measurement"] = chapter["measurement"]
    (output / "abdomen-accuracy.json").write_bytes(encoded({"pass": True, **report}))
    return visit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", required=True, type=Path)
    parser.add_argument("--visit", required=True, type=Path)
    parser.add_argument("--portable", type=Path)
    parser.add_argument("--batch-bundle", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.portable and args.batch_bundle and not (args.reference or args.output):
        args.visit.write_bytes(
            encoded(assemble_declaration(args.freeze, args.portable, args.batch_bundle))
        )
    elif args.reference and args.output and not (args.portable or args.batch_bundle):
        run_gate(json.loads(args.visit.read_bytes()), args.freeze, args.reference, args.output)
    else:
        parser.error("Choose either --portable and --batch-bundle, or --reference and --output")


if __name__ == "__main__":
    main()
