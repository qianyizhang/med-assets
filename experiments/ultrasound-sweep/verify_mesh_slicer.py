"""Compare the runtime slice against pinned CT masks and separately authored node shells."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

import numpy as np
from build_study import volume
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import find_contours

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TRIAL = ROOT / ".artifacts/wave-5b-trial"
PITCH_MM = 0.05
CT_PARTS = {
    "thyroid": "thyroid_gland",
    "trachea": "trachea",
    "carotid-left": "common_carotid_artery_left",
    "carotid-right": "common_carotid_artery_right",
}
CT_MARKS = {
    "thyroid-axial": (
        ("right-w", "width", "right"),
        ("right-ap", "depth", "right"),
        ("left-w", "width", "left"),
        ("left-ap", "depth", "left"),
        ("isthmus-ap", "depth", "isthmus"),
    ),
    "thyroid-right-long": (("right-length", "width", "right"),),
    "thyroid-left-long": (("left-length", "width", "left"),),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def grid(pose, mm_per_unit, lateral_padding=4):
    # A margin ensures contours run beyond the field before clipping.
    padding = 4
    lateral = np.arange(
        -pose["fieldWidthMm"] / 2 - lateral_padding,
        pose["fieldWidthMm"] / 2 + lateral_padding,
        PITCH_MM,
    )
    depth = np.arange(-padding, pose["fieldDepthMm"] + padding, PITCH_MM)
    x, y = np.meshgrid(lateral, depth)
    source = (
        np.asarray(pose["contact"])[:, None, None]
        + (
            np.asarray(pose["width"])[:, None, None] * x
            + np.asarray(pose["beam"])[:, None, None] * y
        )
        / mm_per_unit
    )
    return lateral, depth, source


def line_landmark(values, grids, axis, source_x):
    lateral, depth, source = grids
    valid = (source[0] >= (source_x[0] if source_x[0] is not None else -np.inf)) & (
        source[0] <= (source_x[1] if source_x[1] is not None else np.inf)
    )
    # Select a line from the mask alone. The centre of the broadest maximum
    # plateau makes ties reproducible at the independent 0.05 mm sampling pitch.
    mask = (values >= 0.5) & valid
    if axis == "depth":
        mask = mask.T
        values = values.T
        lateral, depth = depth, lateral
    candidates = []
    for i, row in enumerate(mask):
        edges = np.flatnonzero(np.diff(row, prepend=False, append=False))
        for start, end in zip(edges[::2], edges[1::2], strict=True):
            if start and end < mask.shape[1]:
                candidates.append((end - start, i, start, end))
    length = max(item[0] for item in candidates)
    tied = [item for item in candidates if item[0] == length]
    _, index, start, end = tied[len(tied) // 2]

    def refine(inside, outside):
        if values[index, outside] >= 0.5:
            # A partition edge is exact in source space rather than rounded to a sample.
            coordinate = grids[2][0]
            coordinate = coordinate.T if axis == "depth" else coordinate
            lo, hi = coordinate[index, inside], coordinate[index, outside]
            boundary = next(
                (
                    value
                    for value in source_x
                    if value is not None and min(lo, hi) <= value <= max(lo, hi)
                ),
                None,
            )
            if boundary is None:
                raise ValueError("CT landmark is limited by the acquired field")
            fraction = (boundary - lo) / (hi - lo)
        else:
            lo, hi = values[index, inside], values[index, outside]
            fraction = (0.5 - lo) / (hi - lo)
        return float(lateral[inside] + fraction * (lateral[outside] - lateral[inside]))

    endpoints = [refine(start, start - 1), refine(end - 1, end)]
    at_mm = float(depth[index])
    points = [[point, at_mm] if axis == "width" else [at_mm, point] for point in endpoints]
    return at_mm, points


def sampled_segments(segments, field):
    points = []
    for a, b in segments:
        subdivisions = max(1, int(np.ceil(np.linalg.norm(a - b) / PITCH_MM)))
        points.append(np.linspace(a, b, subdivisions, endpoint=False))
    if not points:
        return np.empty((0, 2))
    points = np.concatenate(points)
    return points[
        (np.abs(points[:, 0]) <= field["fieldWidthMm"] / 2)
        & (points[:, 1] >= 0)
        & (points[:, 1] <= field["fieldDepthMm"])
    ]


def loop_segments(loops):
    return [
        segment for loop in loops for segment in zip(loop, np.roll(loop, -1, axis=0), strict=True)
    ]


def contour_error(reference, candidate, limit):
    if not len(reference) or not len(candidate):
        both_empty = len(reference) == len(candidate) == 0
        return {
            "pass": both_empty,
            "referenceSamples": len(reference),
            "candidateSamples": len(candidate),
            "p95Mm": 0 if both_empty else None,
            "maxMm": 0 if both_empty else None,
        }
    directions = [cKDTree(reference).query(candidate)[0], cKDTree(candidate).query(reference)[0]]
    p95, maximum = (
        max(float(np.percentile(distances, q)) for distances in directions) for q in (95, 100)
    )
    return {
        "pass": p95 <= limit,
        "referenceSamples": len(reference),
        "candidateSamples": len(candidate),
        "p95Mm": p95,
        "maxMm": maximum,
        "directionalP95Mm": {
            "meshToReference": float(np.percentile(directions[0], 95)),
            "referenceToMesh": float(np.percentile(directions[1], 95)),
        },
    }


def endpoint_error(reference, candidate, limit, pose):
    points = candidate.get("endpointsMm") or candidate.get("outsideFieldEndpointsMm")
    errors = np.linalg.norm(np.asarray(points) - reference, axis=1).tolist() if points else None
    reference_in_field = all(
        abs(x) <= pose["fieldWidthMm"] / 2 and 0 <= y <= pose["fieldDepthMm"] for x, y in reference
    )
    return {
        "pass": reference_in_field
        and candidate["status"] == "measured"
        and errors is not None
        and max(errors) <= limit,
        "referenceEndpointsInField": reference_in_field,
        "referenceEndpointsMm": reference,
        "candidateEndpointsMm": points,
        "endpointErrorsMm": errors,
        "maxEndpointErrorMm": max(errors) if errors else None,
        "candidateStatus": candidate["status"],
        "referenceLengthMm": float(np.linalg.norm(np.subtract(*reference))),
        "candidateReason": candidate.get("reason"),
    }


def ct_request(frozen, ct_frames):
    source_case = Path(frozen["sourceCase"])
    coordinate = frozen["coordinateSystem"]
    shape = tuple(coordinate["shape"])
    affine = np.asarray(coordinate["rasMmFromVoxel"])
    mm_per_unit = coordinate["voxelMm"]
    chapters = {}
    for id_, pin in frozen["ctChapters"].items():
        frame_root = ct_frames / pin["sweep"]
        for path, sha256 in pin["inputs"].items():
            if digest(frame_root / path) != sha256:
                raise ValueError(f"Unexpected frozen CT asset: {frame_root / path}")
        if "rasterFiles" in pin:
            if set(pin["rasterFiles"]) != {"scan", "section"}:
                raise ValueError(f"Incomplete reframed raster pair: {id_}")
            for raster in pin["rasterFiles"].values():
                path = ct_frames.parent / raster["path"]
                if path.stat().st_size != raster["bytes"] or digest(path) != raster["sha256"]:
                    raise ValueError(f"Unexpected reframed raster: {path}")
        poses = json.loads((frame_root / "poses.json").read_text())
        if poses[pin["CTFrame"]] != pin["pose"] or pin["workedFrame"] != 12:
            raise ValueError(f"Frozen worked/CT frame mapping differs: {id_}")
        pose = pin["pose"] | {key: pin[key] for key in ("fieldWidthMm", "fieldDepthMm")}
        chapters[id_] = {"id": id_, "pose": pose, "marks": [], "parts": list(CT_PARTS)}
    grids = {id_: grid(chapter["pose"], mm_per_unit) for id_, chapter in chapters.items()}
    references = {}
    for part, source in CT_PARTS.items():
        path = f"segmentations/{source}.nii.gz"
        mask = volume(source_case / path, frozen["volumes"][path], "u1", shape, affine)
        for id_, chapter in chapters.items():
            lateral, depth, coordinates = grids[id_]
            field = ndimage.map_coordinates(
                mask, coordinates, order=1, output=np.float32, mode="constant", prefilter=False
            )
            contours = [
                points[:, ::-1] * PITCH_MM + [lateral[0], depth[0]]
                for points in find_contours(field, 0.5)
            ]
            segments = [
                segment
                for contour in contours
                for segment in zip(contour[:-1], contour[1:], strict=True)
            ]
            reference = references.setdefault(
                id_, {"contours": {}, "marks": {}, "fullCtLandmarks": {}}
            )
            reference["contours"][part] = sampled_segments(segments, chapter["pose"])
            if part == "thyroid":
                wide_grid = grid(chapter["pose"], mm_per_unit, lateral_padding=24)
                wide_field = ndimage.map_coordinates(
                    mask, wide_grid[2], order=1, output=np.float32, mode="constant", prefilter=False
                )
                if any(
                    np.any(edge >= 0.5)
                    for edge in (wide_field[0], wide_field[-1], wide_field[:, 0], wide_field[:, -1])
                ):
                    raise ValueError(f"The reference sampling grid truncates the thyroid: {id_}")
                split = frozen["thyroidPartition"]["lobeDividerXVoxel"]
                half = frozen["thyroidPartition"]["midlineHalfWidthVoxel"]
                divisions = {
                    "right": [split, None],
                    "left": [None, split],
                    "isthmus": [split - half, split + half],
                }
                for label, axis, target in CT_MARKS[id_]:
                    at_mm, points = line_landmark(wide_field, wide_grid, axis, divisions[target])
                    chapter["marks"].append(
                        {
                            "id": label,
                            "part": "thyroid",
                            "axis": axis,
                            "atMm": at_mm,
                            "sourceX": divisions[target],
                        }
                    )
                    reference["marks"][label] = points
                    pinned = frozen["ctChapters"][id_].get("fullCtLandmarks")
                    if pinned is not None:
                        expected = pinned[label]
                        if (
                            expected["axis"] != axis
                            or expected["sourceX"] != divisions[target]
                            or not np.allclose(expected["endpointsMm"], points, atol=1e-6, rtol=0)
                            or abs(expected["atMm"] - at_mm) > 1e-6
                        ):
                            raise ValueError(f"Frozen full CT landmark differs: {id_}/{label}")
                    reference["fullCtLandmarks"][label] = {
                        "longestUnclippedCtLineMm": at_mm,
                        "longestUnclippedCtEndpointsMm": points,
                        "longestUnclippedCtChordMm": float(np.linalg.norm(np.subtract(*points))),
                    }
    return chapters, references


def packed_reference(path):
    raw = path.read_bytes()
    vertex_count, face_count = struct.unpack_from("<II", raw)
    if len(raw) != 8 + 12 * (vertex_count + face_count):
        raise ValueError(f"Incomplete reference mesh: {path}")
    vertices = np.frombuffer(raw, "<f4", vertex_count * 3, 8).reshape((-1, 3))
    faces = np.frombuffer(raw, "<u4", face_count * 3, 8 + 12 * vertex_count).reshape((-1, 3))
    return vertices, faces


def reference_segments(mesh, pose, mm_per_unit):
    from trimesh import Trimesh
    from trimesh.intersections import mesh_plane

    vertices, faces = mesh
    reference = Trimesh(vertices=vertices, faces=faces, process=False)
    if not reference.is_watertight or not reference.is_winding_consistent:
        raise ValueError("Dense authored reference must be a consistently oriented closed shell.")
    normal = np.cross(pose["width"], pose["beam"])
    segments = mesh_plane(reference, normal, pose["contact"])
    local = (segments - pose["contact"]) * mm_per_unit
    return np.stack([local @ pose["width"], local @ pose["beam"]], axis=-1)


def node_request(placement_path, reference_dir, coordinate):
    placement = json.loads(placement_path.read_text())
    grid = placement["voxelGrid"]
    mm_per_unit = coordinate["voxelMm"]
    if (
        grid["case"] != "s1127"
        or grid["shape"] != coordinate["shape"]
        or grid["rasMmFromVoxel"] != coordinate["rasMmFromVoxel"]
        or placement["millimetresPerUnit"] != mm_per_unit
    ):
        raise ValueError("Authored nodes have drifted from the frozen CT grid.")
    expected = {
        "thyroid-node": ["right-cortex", "right-fatty-hilum"],
        "thyroid-node-left": ["left-cortex", "left-fatty-hilum"],
        "thyroid-node-central": [],
    }
    if set(placement["chapters"]) != set(expected):
        raise ValueError("Missing or unexpected authored-node chapter.")
    parts = [part for group in expected.values() for part in group]
    triangles = {part: packed_reference(reference_dir / f"{part}.mesh") for part in parts}
    chapters, references = {}, {}
    for id_, pose in placement["chapters"].items():
        if pose["frame"] != 12 or pose["expectedSectionParts"] != expected[id_]:
            raise ValueError(f"Authored saved-frame task differs: {id_}")
        if ("caliper" in pose) != (id_ == "thyroid-node"):
            raise ValueError(f"Authored short-axis caliper availability differs: {id_}")
        marks = []
        chapters[id_] = {"id": id_, "pose": pose, "marks": marks, "parts": parts}
        segments = {part: reference_segments(triangles[part], pose, mm_per_unit) for part in parts}
        reference = {
            "contours": {part: sampled_segments(cuts, pose) for part, cuts in segments.items()},
            "marks": {},
        }
        if "caliper" in pose:
            mark = pose["caliper"]
            part, at_mm = mark["part"], mark["lateralMm"]
            if part != "right-cortex" or mark["axis"] != "depth" or at_mm != 0:
                raise ValueError("Expected the authored right cortex depth axis at x=0.")
            a, b = np.moveaxis(segments[part], 1, 0)
            crosses = (a[:, 0] < at_mm) != (b[:, 0] < at_mm)
            a, b = a[crosses], b[crosses]
            depths = np.sort(
                a[:, 1] + (at_mm - a[:, 0]) / (b[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
            )
            if len(depths) < 2 or len(depths) % 2:
                raise ValueError("Independent right-node cut lacks the saved short-axis chord")
            start, end = max(depths.reshape(-1, 2), key=lambda pair: pair[1] - pair[0])
            marks.append(
                {"id": "right-node-short-axis", "part": part, "axis": "depth", "atMm": at_mm}
            )
            reference["marks"]["right-node-short-axis"] = [[at_mm, start], [at_mm, end]]
        references[id_] = reference
    return chapters, references


def run_gate(mode, frozen_path, ct_frames, out, placement_path, reference_dir):
    frozen = json.loads(frozen_path.read_text())
    voxel_mm = frozen["coordinateSystem"]["voxelMm"]
    if mode == "ct":
        chapters, references = ct_request(frozen, ct_frames)
        meshes = [
            {"id": mesh["asset"].split(":")[-1], "path": mesh["path"], "sha256": mesh["sha256"]}
            for mesh in frozen["meshes"]
            if mesh["asset"].split(":")[-1] in CT_PARTS
        ]
        provenance = {"frozenInputsSha256": digest(frozen_path)}
        limit = 1.5
    else:
        chapters, references = node_request(
            placement_path, reference_dir, frozen["coordinateSystem"]
        )
        record_path = placement_path.parent / "asset.record.json"
        record = json.loads(record_path.read_text())
        revision = next(
            revision for revision in record["revisions"] if revision["revisionId"] == "r01"
        )
        exports = {export["id"]: export for export in revision["exports"]}
        meshes = []
        for part in next(iter(chapters.values()))["parts"]:
            export = exports[part]
            meshes.append({"id": part, "path": export["path"], "sha256": export["sha256"]})
        provenance = {
            "placementSha256": digest(placement_path),
            "candidateNodeRecordSha256": digest(record_path),
            "independentReferences": {
                file.name: digest(file) for file in reference_dir.glob("*.mesh")
            },
        }
        limit = 0.5

    request = {"mmPerUnit": voxel_mm, "meshes": meshes, "chapters": list(chapters.values())}
    request_path = out / f"{mode}-request.json"
    request_path.write_text(json.dumps(request, indent=2) + "\n")
    cut_bytes = subprocess.check_output(
        ["node", HERE / "mesh-slicer-cuts.mjs", request_path], cwd=ROOT
    )
    (out / f"{mode}-runtime-cuts.json").write_bytes(cut_bytes)
    candidate = json.loads(cut_bytes)
    report = {
        "base": frozen["base"],
        **provenance,
        "samplePitchMm": PITCH_MM,
        "limitMm": limit,
        "chapters": {},
    }
    for id_, chapter in chapters.items():
        reference = references[id_]
        contours = {}
        for part, section in candidate[id_]["sections"].items():
            points = sampled_segments(loop_segments(section.get("loops", [])), chapter["pose"])
            verdict = contour_error(reference["contours"][part], points, limit)
            if mode == "nodes":
                expected = part in chapter["pose"]["expectedSectionParts"]
                verdict["pass"] = (
                    verdict["pass"]
                    and verdict["maxMm"] is not None
                    and verdict["maxMm"] <= limit
                    and bool(len(points)) == expected
                    and (section["status"] == "section") == expected
                )
                verdict["expectedVisibleSection"] = expected
            contours[part] = verdict | {
                "runtimeStatus": section["status"],
                "pass": verdict["pass"] and section["status"] != "unavailable",
            }
        calipers = {
            mark["id"]: endpoint_error(
                reference["marks"][mark["id"]],
                candidate[id_]["calipers"][mark["id"]],
                limit,
                chapter["pose"],
            )
            | {"line": mark}
            | reference.get("fullCtLandmarks", {}).get(mark["id"], {})
            for mark in chapter["marks"]
        }
        report["chapters"][id_] = {
            "contours": contours,
            "calipers": calipers,
            "fieldBoundsMm": [
                [-chapter["pose"]["fieldWidthMm"] / 2, chapter["pose"]["fieldWidthMm"] / 2],
                [0, chapter["pose"]["fieldDepthMm"]],
            ],
        }
    report["pass"] = all(
        check["pass"]
        for chapter in report["chapters"].values()
        for category in ("contours", "calipers")
        for check in chapter[category].values()
    )
    (out / f"{mode}-accuracy.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("ct", "nodes"))
    parser.add_argument("out", type=Path)
    parser.add_argument("--frozen", type=Path, default=TRIAL / "frozen-inputs.json")
    parser.add_argument("--ct-frames", type=Path, default=TRIAL / "ct-frames")
    parser.add_argument("--placement", type=Path)
    parser.add_argument("--references", type=Path)
    args = parser.parse_args()
    if args.mode == "nodes" and (args.placement is None or args.references is None):
        parser.error(
            "Node benchmarking requires the independent placement and reference shell paths."
        )
    result = run_gate(
        args.mode, args.frozen, args.ct_frames, args.out.resolve(), args.placement, args.references
    )
    for id_, chapter in result["chapters"].items():
        print(
            id_,
            {
                part: round(value["p95Mm"], 3)
                if value["p95Mm"] is not None
                else value["runtimeStatus"]
                for part, value in chapter["contours"].items()
            },
            {mark: value["endpointErrorsMm"] for mark, value in chapter["calipers"].items()},
        )
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
