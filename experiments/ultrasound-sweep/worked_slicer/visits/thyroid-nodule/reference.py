"""Replay independent CT-mask and smooth-nodule references for the eight saved cuts."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from build_study import body_surface, volume
from build_thyroid import neck_surface
from scipy.ndimage import map_coordinates
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from trimesh.proximity import closest_point_naive
from verify_mesh_slicer import (
    CT_MARKS,
    PITCH_MM,
    contour_error,
    digest,
    endpoint_error,
    grid,
    line_landmark,
    loop_segments,
    packed_reference,
    sampled_segments,
)

from assetkit.registry import AssetRegistry, RecordExportRef

STUDY = Path(__file__).resolve().parents[3]
REPO = STUDY.parents[1]
LESION = "worked-nodule"
SUPERIOR = "thyroid-axial-superior"
LESION_MARKS = {
    "thyroid-nodule-trans": {"nodule-width": "width", "nodule-ap": "depth"},
    "thyroid-nodule-long": {"nodule-length": "width"},
}
LESION_VISIBLE = {
    "thyroid-right-long-nodule",
    "thyroid-nodule-trans",
    "thyroid-nodule-long",
    "thyroid-node-central",
}
# The authoring recipe defines these radii and the right-lobe centre in RAS mm.
CENTER_RAS_MM = np.array([20.2, 162.5, 267.3])
RADII_MM = np.array([4.0, 5.5, 7.0])
CT_LIMIT_MM = 1.5
AUTHORED_LIMIT_MM = 0.5
MASKS = {
    "thyroid": "thyroid_gland",
    "trachea": "trachea",
    "carotid-left": "common_carotid_artery_left",
    "carotid-right": "common_carotid_artery_right",
}


def load_volume(frozen, name, dtype):
    coordinate = frozen["coordinateSystem"]
    source = Path(os.environ.get("S1127_CASE", frozen["sourceCase"]))
    return volume(
        source / name,
        frozen["volumes"][name],
        dtype,
        tuple(coordinate["shape"]),
        np.asarray(coordinate["rasMmFromVoxel"]),
    )


def central_isthmus_landmark(values, sampled_grid, pose, split, bounds, mm_per_unit):
    """Use the actual midline, with both CT endpoints inside the isthmus partition."""
    lateral, depth, coordinates = sampled_grid
    chords = []
    for index, ray in enumerate(values.T):
        source_x = coordinates[0, :, index]
        if not np.any((bounds[0] <= source_x) & (source_x <= bounds[1])):
            continue
        edges = np.flatnonzero(np.diff(ray >= 0.5, prepend=False, append=False))
        for start, end in zip(edges[::2], edges[1::2], strict=True):
            if start == 0 or end >= len(ray):
                continue
            points = np.array(
                [
                    depth[out]
                    + (depth[inside] - depth[out]) * (0.5 - ray[out]) / (ray[inside] - ray[out])
                    for inside, out in ((start, start - 1), (end - 1, end))
                ]
            )
            x = (
                pose["contact"][0]
                + (pose["width"][0] * lateral[index] + pose["beam"][0] * points) / mm_per_unit
            )
            centered = abs(x.mean() - split)
            if centered < 0.15 and np.all((bounds[0] <= x) & (x <= bounds[1])):
                chords.append((centered, lateral[index], points))
    if not chords:
        raise ValueError("The superior CT plane has no traceable central isthmus AP chord.")
    _, at_mm, points = min(chords, key=lambda row: row[0])
    return float(at_mm), [[float(at_mm), float(y)] for y in points]


def clavicle_and_sternum(frozen):
    return np.logical_or.reduce(
        [
            load_volume(frozen, f"segmentations/{name}.nii.gz", "u1")
            for name in ("clavicula_left", "clavicula_right", "sternum")
        ]
    ).astype(np.uint8)


def anterior_samples(volume, pose, endpoints, mm_per_unit, order=0):
    """Sample the rows from skin to the complete caliper segment, including endpoints."""
    chord = np.linspace(*endpoints, num=121)
    lateral = chord[:, 0][None, :]
    depth = np.linspace(0, 1, 301)[:, None] * chord[:, 1][None, :]
    xyz = (
        np.asarray(pose["contact"])[:, None, None]
        + (
            np.asarray(pose["width"])[:, None, None] * lateral
            + np.asarray(pose["beam"])[:, None, None] * depth
        )
        / mm_per_unit
    )
    return map_coordinates(volume, xyz, order=order, prefilter=False, output=np.float32)


def visible_left_width(values, sampled_grid, pose, split, mm_per_unit, bone):
    """Choose the longest full left-lobe chord with clear incoming beam paths."""
    lateral, depth, coordinates = sampled_grid
    matches = []
    for index, row in enumerate(values):
        source_x = coordinates[0, index]
        valid = (row >= 0.5) & (source_x <= split)
        edges = np.flatnonzero(np.diff(valid, prepend=False, append=False))

        def boundary(inside, outside, row=row, source_x=source_x):
            if row[outside] >= 0.5:
                x0, x1 = source_x[[inside, outside]]
                fraction = (split - x0) / (x1 - x0)
            else:
                lo, hi = row[[inside, outside]]
                fraction = (0.5 - lo) / (hi - lo)
            return float(lateral[inside] + fraction * (lateral[outside] - lateral[inside]))

        for start, end in zip(edges[::2], edges[1::2], strict=True):
            if not start or end >= len(row):
                continue
            a, b = boundary(start, start - 1), boundary(end - 1, end)
            y = float(depth[index])
            if max(abs(a), abs(b)) < pose["fieldWidthMm"] / 2 and 0 < y < pose["fieldDepthMm"]:
                matches.append((b - a, y, a, b))

    for _, depth_mm, start_mm, end_mm in sorted(matches, reverse=True):
        endpoints = [[start_mm, depth_mm], [end_mm, depth_mm]]
        if not anterior_samples(bone, pose, endpoints, mm_per_unit).any():
            return depth_mm, endpoints
    raise ValueError("The saved superior CT section has no visible left width chord.")


def ct_reference(chapter, frozen, bone):
    """Read the native masks and select full chords independently of the delivered mesh."""
    pose = chapter["pose"]
    mm_per_unit = frozen["coordinateSystem"]["voxelMm"]
    sampled_grid = grid(pose, mm_per_unit, lateral_padding=12)
    lateral, depth, coordinates = sampled_grid
    contours = {}
    endpoints = {}
    for key, name in MASKS.items():
        mask = load_volume(frozen, f"segmentations/{name}.nii.gz", "u1")
        values = map_coordinates(
            mask,
            coordinates,
            order=1,
            prefilter=False,
            mode="constant",
            output=np.float32,
        )
        traces = [
            points[:, ::-1] * PITCH_MM + [lateral[0], depth[0]]
            for points in find_contours(values, 0.5)
        ]
        if key == "thyroid":
            contour = np.concatenate(traces)
            if (
                abs(contour[:, 0]).max() >= pose["fieldWidthMm"] / 2
                or contour[:, 1].min() <= 0
                or contour[:, 1].max() >= pose["fieldDepthMm"]
            ):
                raise ValueError("The superior scan clips the independent gland contour.")
        contours[key] = sampled_segments(
            [edge for trace in traces for edge in zip(trace[:-1], trace[1:], strict=True)], pose
        ).tolist()
        if key == "thyroid":
            if any(
                np.any(edge >= 0.5) for edge in (values[0], values[-1], values[:, 0], values[:, -1])
            ):
                raise ValueError("The independent transverse gland sample loses a field boundary.")
            split = frozen["thyroidPartition"]["lobeDividerXVoxel"]
            half = frozen["thyroidPartition"]["midlineHalfWidthVoxel"]
            bounds = {
                "right": [split, None],
                "left": [None, split],
                "isthmus": [split - half, split + half],
            }
            marks = {mark["id"]: mark for mark in chapter["marks"]}
            for key, axis, target in CT_MARKS["thyroid-axial"]:
                if target == "isthmus":
                    at_mm, points = central_isthmus_landmark(
                        values, sampled_grid, pose, split, bounds[target], mm_per_unit
                    )
                elif key == "left-w":
                    at_mm, points = visible_left_width(
                        values, sampled_grid, pose, split, mm_per_unit, bone
                    )
                else:
                    at_mm, points = line_landmark(values, sampled_grid, axis, bounds[target])
                mark = marks[key]
                if (
                    mark["part"] != "thyroid"
                    or mark["axis"] != axis
                    or mark["sourceX"] != bounds[target]
                    or not np.isclose(mark["atMm"], at_mm)
                ):
                    raise ValueError(
                        f"Superior transverse mark differs from the native CT line: {key}"
                    )
                endpoints[key] = points
    return contours, endpoints


def nodule_reference(chapter, affine):
    """Cut the pre-tessellation analytic ellipsoid and solve each 1D chord exactly."""
    pose = chapter["pose"]
    axes = np.asarray([pose["width"], pose["beam"]])
    delta = (affine[:3, :3] @ pose["contact"] + affine[:3, 3] - CENTER_RAS_MM) / RADII_MM
    scaled = axes / RADII_MM
    quadratic = scaled @ scaled.T
    center = -np.linalg.solve(quadratic, scaled @ delta)
    radius = 1.0 - np.linalg.norm(delta + center @ scaled) ** 2
    if chapter["id"] == SUPERIOR:
        normal = np.cross(*axes)
        lesion_to_plane_mm = (delta * RADII_MM) @ normal
        clearance_mm = lesion_to_plane_mm - np.linalg.norm(RADII_MM * normal)
        if normal[2] <= 0 or clearance_mm <= chapter["stepMm"] * chapter["evidenceFrame"]:
            raise ValueError("The superior survey plane clearance does not cover the saved sweep.")

    if (radius > 0) != (chapter["id"] in LESION_VISIBLE):
        raise ValueError(f"The authored lesion cut disagrees with the saved task: {chapter['id']}")
    if radius <= 0:
        return [], {}
    eigenvalues, vectors = np.linalg.eigh(quadratic)
    theta = np.linspace(0, 2 * np.pi, 2048, endpoint=False)
    scaled_circle = np.stack([np.cos(theta), np.sin(theta)], axis=-1) * np.sqrt(
        radius / eigenvalues
    )
    contour = center + np.einsum("ij,kj->ik", scaled_circle, vectors)
    if (
        abs(contour[:, 0]).max() > pose["fieldWidthMm"] / 2
        or contour[:, 1].min() < 0
        or contour[:, 1].max() > pose["fieldDepthMm"]
    ):
        raise ValueError(f"The visible saved lesion contour is clipped: {chapter['id']}")
    point_pairs = {}
    for mark in chapter["marks"]:
        if mark["part"] != LESION:
            continue
        axis = LESION_MARKS[chapter["id"]][mark["id"]]
        varying = 0 if axis == "width" else 1
        fixed = 1 - varying
        if mark["axis"] != axis or abs(mark["atMm"] - center[fixed]) > 1e-8:
            raise ValueError(f"Lesion caliper moved off the independent major chord: {mark['id']}")
        extent = np.sqrt(radius / quadratic[varying, varying])
        points = np.tile(center, (2, 1))
        points[:, varying] += [-extent, extent]
        point_pairs[mark["id"]] = points.tolist()
    return contour.tolist(), point_pairs


def surface_contact(chapters, frozen, torso_path, ct):
    """Independently intersect the fitted and native surfaces with the authored planes."""
    surfaces = [neck_surface(body_surface(ct)[0]), packed_reference(torso_path)]
    bodies = [Trimesh(vertices=v, faces=f, process=False) for v, f in surfaces]
    mm_per_unit = frozen["coordinateSystem"]["voxelMm"]
    hits = {}
    for chapter in chapters:
        if chapter["id"] not in {SUPERIOR, *LESION_MARKS}:
            continue
        pose = chapter["pose"]
        contact = np.asarray(pose["contact"])
        axes = np.asarray([pose["width"], pose["beam"]])
        aperture = np.linspace(-pose["fieldWidthMm"] / 2, pose["fieldWidthMm"] / 2, 17)
        depths = []
        for body in bodies:
            segments = (mesh_plane(body, np.cross(*axes), contact) - contact) @ axes.T * mm_per_unit
            a, b = np.moveaxis(segments, 1, 0)
            depths.append([])
            for lateral in aperture:
                crosses = (a[:, 0] < lateral) != (b[:, 0] < lateral)
                start, end = a[crosses], b[crosses]
                if not len(start):
                    raise ValueError(
                        f"The probe aperture leaves the registered surface: {chapter['id']}"
                    )
                hit = np.min(
                    start[:, 1]
                    + (end[:, 1] - start[:, 1])
                    * (lateral - start[:, 0])
                    / (end[:, 0] - start[:, 0])
                )
                depths[-1].append(round(float(hit), 8))
        if max(abs(surface[8]) for surface in depths) > 0.5 or min(depths[0]) < -5:
            raise ValueError(f"The probe loses native or fitted contact: {chapter['id']}")
        hits[chapter["id"]] = {
            "lateralMm": aperture.tolist(),
            "nativeFirstHitMm": depths[0],
            "fittedFirstHitMm": depths[1],
        }
    return hits


def lesion_registration(meshes, affine):
    """Prove closed lesion containment using independent host winding and clearance."""
    shell = []
    for key in ("thyroid", LESION):
        vertices, faces = packed_reference(REPO / meshes[key]["path"])
        points_mm = np.einsum("ij,kj->ik", vertices, affine[:3, :3]) + affine[:3, 3]
        body = Trimesh(vertices=points_mm, faces=faces, process=False)
        if not body.is_watertight or not body.is_winding_consistent:
            raise ValueError(f"The registered {key} must have closed, consistently wound topology.")
        shell.append(body)
    host, lesion = shell
    minimum = np.inf
    min_winding = np.inf
    for block in np.array_split(lesion.vertices, 48):
        _, distances, _ = closest_point_naive(host, block)
        minimum = min(minimum, float(distances.min()))
        a, b, c = np.moveaxis(host.triangles[None, :, :, :] - block[:, None, None, :], 2, 0)
        la, lb, lc = (np.linalg.norm(v, axis=-1) for v in (a, b, c))
        numerator = np.einsum("...i,...i->...", a, np.cross(b, c))
        denominator = (
            la * lb * lc
            + np.einsum("...i,...i->...", a, b) * lc
            + np.einsum("...i,...i->...", b, c) * la
            + np.einsum("...i,...i->...", c, a) * lb
        )
        winding = abs(np.arctan2(numerator, denominator).sum(axis=-1) / (2 * np.pi))
        min_winding = min(min_winding, float(winding.min()))
    longest_edge = float(lesion.edges_unique_length.max())
    # The distance function is 1-Lipschitz. A face cannot cross the host if its
    # vertices lie inside and the nearest boundary is beyond its longest edge.
    if min_winding < 0.99 or minimum <= longest_edge:
        raise ValueError("The smooth lesion crosses or approaches the r04 gland boundary.")
    if not np.allclose(lesion.bounds.mean(axis=0), CENTER_RAS_MM, atol=2e-5, rtol=0):
        raise ValueError(
            "The registered lesion's physical centre differs from its authoring recipe."
        )
    return {
        "sampledLesionVertices": len(lesion.vertices),
        "triangles": len(lesion.faces),
        "minimumHostVertexClearanceMm": minimum,
        "maxLesionEdgeMm": longest_edge,
        "minimumFullShellClearanceBoundMm": minimum - longest_edge,
        "minimumHostWinding": min_winding,
        "centreRasMm": lesion.bounds.mean(axis=0).tolist(),
    }


def run_gate(visit, frozen_path, output, reference_path=None):
    """Rebuild references, verify their pin, and compare exact delivered runtime cuts."""
    frozen = json.loads(frozen_path.read_bytes())
    config = visit["record"]["workedSlicer"]
    coords = config["coordinates"]
    affine = np.asarray(coords["rasMmFromVoxel"])
    if any(
        coords[key] != frozen["coordinateSystem"][key]
        for key in ("rasMmFromVoxel", "voxelMm", "shape")
    ):
        raise ValueError("Nodule registration differs from the pinned s1127 coordinate system.")

    registry = AssetRegistry.load_records(
        REPO, sorted({part["ref"]["record"] for part in config["parts"]})
    )
    meshes = {}
    for part in config["parts"]:
        if part["id"] not in {LESION, "torso", *MASKS}:
            continue
        _, _, export = registry.require_record_export(RecordExportRef.model_validate(part["ref"]))
        if (part["sha256"], part["bytes"]) != (export.sha256, export.bytes):
            raise ValueError(f"AssetKit identity differs for {part['id']}.")
        meshes[part["id"]] = {"id": part["id"], "sha256": export.sha256, "path": str(export.path)}

    outline = config["chapters"]
    if len(outline) != 8 or {chapter["id"] for chapter in outline} != {
        SUPERIOR,
        "thyroid-right-long-nodule",
        "thyroid-left-long",
        "thyroid-node",
        "thyroid-node-left",
        "thyroid-node-central",
        *LESION_MARKS,
    }:
        raise ValueError("Nodule references require every saved chapter.")
    torso_path = REPO / meshes.pop("torso")["path"]
    ct = load_volume(frozen, "ct.nii.gz", "<i2")
    bone = clavicle_and_sternum(frozen)
    reference = {
        "frozenInputsSha256": digest(frozen_path),
        "meshSha256": {key: item["sha256"] for key, item in meshes.items()},
        "surfaceContact": surface_contact(outline, frozen, torso_path, ct),
        "chapters": {},
    }
    requests = []
    for chapter in outline:
        key, pose = chapter["id"], chapter["pose"]
        if chapter["evidenceFrame"] != 12:
            raise ValueError(f"Nodule saved evidence frame changed: {key}.")
        lesion, authored_marks = nodule_reference(chapter, affine)
        contours, marks = ct_reference(chapter, frozen, bone) if key == SUPERIOR else ({}, {})
        check = {
            "pose": pose,
            "contours": contours | {LESION: lesion},
            "marks": marks | authored_marks,
        }
        reference["chapters"][key] = check
        requests.append(
            {
                "id": key,
                "pose": pose,
                "parts": list(check["contours"]),
                "marks": [mark for mark in chapter["marks"] if mark["id"] in check["marks"]],
            }
        )

    output.mkdir(parents=True, exist_ok=True)
    ref_bytes = (json.dumps(reference, indent=2, allow_nan=False) + "\n").encode()
    (output / "nodule-reference.json").write_bytes(ref_bytes)
    if reference_path is not None and reference_path.read_bytes() != ref_bytes:
        raise ValueError("Nodule reference did not reproduce the independently pinned bytes.")
    request_path = output / "nodule-request.json"
    request_path.write_text(
        json.dumps(
            {
                "mmPerUnit": coords["voxelMm"],
                "meshes": list(meshes.values()),
                "chapters": requests,
            },
            indent=2,
        )
        + "\n"
    )
    raw = subprocess.check_output(["node", STUDY / "mesh-slicer-cuts.mjs", request_path], cwd=REPO)
    (output / "nodule-runtime-cuts.json").write_bytes(raw)
    runtime = json.loads(raw)
    result = {}
    for chapter in requests:
        key, pose = chapter["id"], chapter["pose"]
        expected, actual = reference["chapters"][key], runtime[key]
        result[key] = {"contours": {}, "calipers": {}}
        for part, points in expected["contours"].items():
            section = actual["sections"][part]
            sampled = sampled_segments(loop_segments(section.get("loops", [])), pose)
            limit = AUTHORED_LIMIT_MM if part == LESION else CT_LIMIT_MM
            error = contour_error(np.asarray(points), sampled, limit)
            valid_status = section["status"] == ("section" if len(points) else "empty")
            error["pass"] &= valid_status and (part != LESION or error["maxMm"] <= limit)
            if key == SUPERIOR and part == "thyroid" and section["loops"]:
                outline_mm = np.concatenate(section["loops"])
                field_margins = [
                    pose["fieldWidthMm"] / 2 - float(abs(outline_mm[:, 0]).max()),
                    float(outline_mm[:, 1].min()),
                    pose["fieldDepthMm"] - float(outline_mm[:, 1].max()),
                ]
                error["minimumFieldMarginMm"] = min(field_margins)
                error["pass"] &= min(field_margins) > 0
            result[key]["contours"][part] = error | {
                "limitMm": limit,
                "runtimeStatus": section["status"],
            }
        for mark in chapter["marks"]:
            id_ = mark["id"]
            limit = AUTHORED_LIMIT_MM if mark["part"] == LESION else CT_LIMIT_MM
            observed = actual["calipers"][id_]
            endpoints = expected["marks"][id_]
            comparison = endpoint_error(endpoints, observed, limit, pose)
            witnesses = {}
            for name, points in (
                ("reference", endpoints),
                ("runtime", observed.get("endpointsMm")),
            ):
                if points is None:
                    continue
                touched = int(
                    np.count_nonzero(anterior_samples(bone, pose, points, coords["voxelMm"]))
                )
                peak = round(
                    float(anterior_samples(ct, pose, points, coords["voxelMm"], order=1).max()), 3
                )
                witnesses[name] = {"labeledBoneSamples": touched, "peakCtHu": peak}
                comparison["pass"] &= touched == 0
            result[key]["calipers"][id_] = comparison | {
                "limitMm": limit,
                "anteriorBeams": witnesses,
            }

    passed = all(
        row["pass"]
        for checks in result.values()
        for group in checks.values()
        for row in group.values()
    )
    (output / "nodule-accuracy.json").write_text(
        json.dumps(
            {
                "referenceSha256": digest(output / "nodule-reference.json"),
                "runtimeCutsSha256": digest(output / "nodule-runtime-cuts.json"),
                "lesionRegistration": lesion_registration(meshes, affine),
                "chapters": result,
                "pass": passed,
            },
            indent=2,
        )
        + "\n"
    )
    if not passed:
        failed = [
            f"{key}/{part}"
            for key, row in result.items()
            for group in row.values()
            for part, check in group.items()
            if not check["pass"]
        ]
        raise ValueError(
            f"Independent nodule contour or endpoint gate failed: {', '.join(failed)}."
        )
    return runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visit", type=Path, default=Path(__file__).with_name("visit.json"))
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run_gate(json.loads(args.visit.read_bytes()), args.frozen, args.output, args.reference)


if __name__ == "__main__":
    main()
