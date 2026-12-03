"""Replay the s1233 biliary contact, wall calipers, and stone-shadow probes."""

import argparse
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from build_abdomen import contact_point
from build_study import body_surface, volume
from scipy.ndimage import map_coordinates
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import (
    contour_error,
    digest,
    endpoint_error,
    grid,
    loop_segments,
    packed_reference,
    sampled_segments,
)

from assetkit.registry import AssetRegistry, BytePin, ExportRef
from assetkit.ultrasound import read_s1233_voxel_grid

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2]
REPO = STUDY.parents[1]
DEFAULT_SOURCE = REPO.parent / "tb3/runs/br004-v1/source/s1233"
FROZEN_SHA = "92a28315610f4fb9be5a3df90fab40771d7d4e800f326b5df4970763cfc5a6ff"
DONOR = REPO / "models/gallbladder_s1233/exports/r01/gallbladder.mesh"
DONOR_SHA = "81c30eed83a085371ec5ce2468743cf4197fc3d73753e1548203e1c0f61200b8"
WALL = "biliary-wall"
LUMEN = "biliary-lumen"
SUPINE = "calculus-supine"
ROLL = "calculus-decubitus"
LONGITUDINAL = ("biliary-stone-supine", "biliary-stone-roll")
TRANSVERSE = "biliary-stone-transverse"
STONE_FOR = dict(zip((*LONGITUDINAL, TRANSVERSE), (SUPINE, ROLL, SUPINE), strict=True))
CT_LIMIT = 1.5
AUTHORED_LIMIT = 0.5
# Both centers share the longitudinal plane. The transverse plane goes
# through the supine center and turns roughly 90 degrees around the beam.
ROOT_BEAM = np.array([0.5489579688501267, -0.8184464262856433, 0.16967791764458462])
ROOT_WIDTH = np.array([-0.8352327246132281, -0.5449309286164767, 0.07373315924567404])


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def unit(vector):
    return vector / np.linalg.norm(vector)


def cut(mesh, pose, scale):
    width = np.array(pose["width"])
    beam = np.array(pose["beam"])
    segments = mesh_plane(mesh, np.cross(width, beam), pose["contact"])
    local = (segments - pose["contact"]) * scale
    return np.stack([local @ width, local @ beam], axis=-1)


def chord(segments, lateral):
    hits = []
    for start, end in segments:
        if (start[0] < lateral) != (end[0] < lateral):
            fraction = (lateral - start[0]) / (end[0] - start[0])
            hits.append(start[1] + fraction * (end[1] - start[1]))
    hits.sort()
    return np.asarray(hits)


def make_pose(body, supine, roll, *, transverse):
    cross = np.cross(ROOT_BEAM, ROOT_WIDTH)
    pitch = 0 if transverse else 5
    beam = unit(ROOT_BEAM + np.tan(np.deg2rad(10)) * ROOT_WIDTH + np.tan(np.deg2rad(pitch)) * cross)
    marker = cross if transverse else unit(roll - supine)
    width = unit(marker - (marker @ beam) * beam)
    target = supine if transverse else (supine + roll) / 2
    return {
        "contact": contact_point(target, beam, body).tolist(),
        "beam": beam.tolist(),
        "width": width.tolist(),
        "fieldWidthMm": 108,
        "fieldDepthMm": 133,
        "probeWidthMm": 30,
    }


def load_parts(config):
    registry = AssetRegistry.discover(REPO)
    native_grid = read_s1233_voxel_grid(REPO)
    mesh_info = {}
    meshes = {}
    for part in config["parts"]:
        export = registry.require_export(ExportRef.from_json(part["ref"], context=part["id"]), expected=BytePin(part["sha256"], part["bytes"]))
        if export.voxel_grid != native_grid:
            raise ValueError(f"Wrong registered frame for the biliary part: {part['id']}")
        path = export.local_path
        if path is None:
            raise ValueError(f"Section requires local mesh bytes for {export.ref.key}")
        if (digest(path), path.stat().st_size) != (part["sha256"], part["bytes"]):
            raise ValueError(f"Mesh bytes differ from the declaration: {part['id']}")
        vertices, faces = packed_reference(path)
        mesh = Trimesh(vertices=vertices, faces=faces, process=False)
        if not part["displayOnly"] and (not mesh.is_watertight or not mesh.is_winding_consistent):
            raise ValueError(f"Section requires a consistently wound closed shell: {part['id']}")
        mesh_info[part["id"]] = {
            "id": part["id"],
            "path": str(path),
            "sha256": part["sha256"],
        }
        meshes[part["id"]] = mesh
    return meshes, mesh_info


def source_data(frozen):
    root = Path(os.environ.get("S1233_CASE", DEFAULT_SOURCE))
    coords = frozen["coordinateSystem"]
    shape = tuple(coords["shape"])
    affine = np.array(coords["rasMmFromVoxel"])

    def read(name, dtype):
        return volume(root / name, frozen["volumes"][name], dtype, shape, affine)

    ct = read("ct.nii.gz", "<i2")
    gallbladder = read("segmentations/gallbladder.nii.gz", "u1")
    return ct, gallbladder


def native_contour(mask, pose, scale):
    lateral, depth, xyz = grid(pose, scale, lateral_padding=8)
    labels = map_coordinates(
        mask, xyz, order=1, mode="constant", prefilter=False, output=np.float32
    )
    segments = []
    for contour in find_contours(labels, 0.5):
        points = np.column_stack(
            [
                lateral[0] + contour[:, 1] * (lateral[1] - lateral[0]),
                depth[0] + contour[:, 0] * (depth[1] - depth[0]),
            ]
        )
        segments.extend(zip(points[:-1], points[1:], strict=True))
    return sampled_segments(segments, pose)


def surface_agreement(body, torso, pose, scale):
    contact = np.array(pose["contact"])
    width = np.array(pose["width"])
    beam = np.array(pose["beam"])
    torso_slice = cut(torso, pose, scale)
    rows = []
    for x in (-15, -10, -5, 0, 5, 10, 15):
        target = contact + (width * x + beam * 50) / scale
        native = (contact_point(target, beam, body) - contact) @ beam * scale
        fitted = chord(torso_slice, x)
        if not len(fitted) or abs(fitted[0] - native) > 1.0:
            raise ValueError("Fitted aperture differs from the native surface by over 1 mm")
        if x == 0 and max(abs(native), abs(fitted[0])) > 1.0:
            raise ValueError("The probe center is off the registered surface")
        rows.append({"lateralMm": x, "nativeMm": float(native), "fittedMm": float(fitted[0])})
    return rows


def wall_endpoints(chapter, slices, donor):
    marks = chapter["marks"]
    if not marks:
        return {}
    if len(marks) != 1 or any(
        marks[0][key] != value
        for key, value in {"part": WALL, "axis": "depth", "span": "anterior"}.items()
    ):
        raise ValueError("The biliary caliper must select the anterior wall thickness")
    mark = marks[0]
    x = mark["atMm"]
    wall = chord(slices[WALL], x)
    lumen = chord(slices[LUMEN], x)
    exterior = chord(donor, x)
    if (
        len(wall) < 2
        or len(lumen) != 2
        or len(exterior) != 2
        or abs(wall[0] - exterior[0]) >= 0.3
        or not 0 <= lumen[0] - wall[1] <= 0.8
        or wall[1] - wall[0] >= 3.0
        or lumen[1] - lumen[0] < 8
    ):
        raise ValueError(
            f"The saved first wall chord is not a visible anterior wall: {chapter['id']}"
        )
    return {mark["id"]: [[x, float(value)] for value in wall[:2]]}


def material_before(ct, pose, x, y, scale):
    depth = np.arange(4, y - 0.5, 0.5)
    points = (
        np.array(pose["contact"])[:, None]
        + (np.array(pose["width"])[:, None] * x + np.array(pose["beam"])[:, None] * depth) / scale
    )
    return map_coordinates(ct, points, order=1, prefilter=False, output=np.float32)


def shadow_probe(ct, chapter, slices, scale):
    pose = chapter["pose"]
    stone = chapter["shadowPart"]
    outline = np.asarray(slices[stone]).reshape(-1, 2)
    if not len(outline):
        raise ValueError(f"The stone misses the acquired plane: {chapter['id']}")
    left, right = outline[:, 0].min(), outline[:, 0].max()
    hidden = []
    visible = []
    echo = []
    anterior_hu = []
    depth = pose["fieldDepthMm"]
    # Use the middle projected stone beams, separated from the antialiased
    # transition at the two edges of the shadow.
    step = depth / 336
    columns = (np.arange(500) - 249.5) * step
    center = (left + right) / 2
    if right - left < 5:
        raise ValueError("The projected calculus is too narrow to demonstrate shadow")
    for x in columns[np.abs(columns - center) < (right - left) * 0.27][::2]:
        start, end = chord(slices[stone], x)
        native = material_before(ct, pose, x, start, scale)
        if np.any(native > 300):
            raise ValueError("A bright native obstacle lies anterior to the authored calculus")
        anterior_hu.append(float(native.max()))
        y = (np.ceil(start / step + 6.5) - 6.5) * step
        echo.append([float(x), float(y)])
        for behind in (4, 8, 12):
            if end + behind < depth - 2:
                hidden.append([float(x), float(end + behind)])
    for x in np.linspace(-32, 36, 35):
        if left - 2 < x < right + 2:
            continue
        for part in ("biliary-liver", WALL, LUMEN):
            spans = chord(slices[part], x)
            for start, end in zip(spans[::2], spans[1::2], strict=True):
                start = max(start, 28)
                end = min(end, depth - 2)
                if end - start > 2:
                    visible.append([float(x), float((start + end) / 2)])
    if min(len(hidden), len(visible), len(echo)) < 3:
        raise ValueError("The saved shadow does not have enough positive and negative controls")
    return {
        "pose": pose,
        "hiddenSamples": hidden,
        "visibleSamples": visible,
        "stoneEchoSamples": echo,
        "shadowCenterMm": float(center),
        "stoneLateralExtentMm": [float(left), float(right)],
        "maxAnteriorHu": max(anterior_hu),
    }


def scrub_visibility(ct, chapter, meshes, scale):
    """Confirm the stone stays inside the lumen and reachable across the scrub."""
    pose = chapter["pose"]
    normal = np.cross(pose["width"], pose["beam"])
    results = []
    for frame in range(chapter["frames"]):
        offset = (frame - chapter["evidenceFrame"]) * chapter["stepMm"] / scale
        moved = {**pose, "contact": (np.array(pose["contact"]) + normal * offset).tolist()}
        stone = cut(meshes[chapter["shadowPart"]], moved, scale)
        lumen = cut(meshes[LUMEN], moved, scale)
        left, right = stone[..., 0].min(), stone[..., 0].max()
        clearances = []
        for x in np.linspace(left + 0.15, right - 0.15, 33):
            stone_hits = chord(stone, x)
            lumen_hits = chord(lumen, x)
            for near, far in zip(stone_hits[::2], stone_hits[1::2], strict=True):
                clearance = max(
                    (
                        min(near - first, last - far)
                        for first, last in zip(lumen_hits[::2], lumen_hits[1::2], strict=True)
                    ),
                    default=-1,
                )
                clearances.append(clearance)
        center = (left + right) / 2
        near, far = chord(stone, center)[[0, -1]]
        peak = float(material_before(ct, moved, center, near, scale).max())
        if (
            min(clearances) <= 0
            or right - left < 5
            or far + 4 >= pose["fieldDepthMm"]
            or peak > 300
        ):
            raise ValueError(
                f"The stone and shadow leave their teaching window at {chapter['id']}/{frame}"
            )
        results.append(
            {
                "frame": frame,
                "stoneWidthMm": float(right - left),
                "sampledLumenClearanceMm": float(min(clearances)),
                "centralBeamPeakAnteriorHu": peak,
            }
        )
    return results


def runtime_cuts(mesh_info, requests, scale, output):
    request = output / "biliary-cuts-request.json"
    write_json(
        request, {"mmPerUnit": scale, "meshes": list(mesh_info.values()), "chapters": requests}
    )
    data = subprocess.check_output(
        ["node", str(STUDY / "mesh-slicer-cuts.mjs"), str(request)], cwd=REPO
    )
    (output / "biliary-runtime-cuts.json").write_bytes(data)
    return json.loads(data)


def run_gate(visit, frozen_path, reference_path, output):
    """Rebuild exact independent claims and compare them with the runtime cuts."""
    if digest(frozen_path) != FROZEN_SHA:
        raise ValueError("The native s1233 freeze differs from the reviewed identity")
    if digest(DONOR) != DONOR_SHA:
        raise ValueError("The original s1233 gallbladder exterior differs")
    frozen = json.loads(frozen_path.read_bytes())
    config = visit["record"]["workedSlicer"]
    if (config["coordinates"], config["material"]) != (
        frozen["coordinateSystem"],
        frozen["material"],
    ):
        raise ValueError("The biliary frame and material must match the common s1233 freeze")
    donor_vertices, donor_triangles = packed_reference(DONOR)
    donor = Trimesh(vertices=donor_vertices, faces=donor_triangles, process=False)
    meshes, info = load_parts(config)
    body_ct, gallbladder_mask = source_data(frozen)
    body = body_surface(body_ct)[0]
    scale = config["coordinates"]["voxelMm"]
    supine = meshes[SUPINE].vertices.mean(axis=0)
    roll = meshes[ROLL].vertices.mean(axis=0)
    distance = float(np.linalg.norm((supine - roll) * scale))
    references = {}
    requests = []
    shadows = {"chapters": {}, "stoneDisplacementRasMm": distance}
    for chapter in config["chapters"]:
        key = chapter["id"]
        if chapter["shadowPart"] != STONE_FOR[key] or chapter["evidenceFrame"] != 12:
            raise ValueError(f"Wrong saved frame or stone state: {key}")
        pose = make_pose(body, supine, roll, transverse=key == TRANSVERSE)
        if any(
            not np.allclose(pose[field], chapter["pose"][field], atol=1e-8, rtol=0)
            for field in pose
        ):
            raise ValueError(f"The declared pose differs from its native contact replay: {key}")
        pose = chapter["pose"]
        active = [name for name in chapter["parts"] if name != "biliary-torso"]
        slices = {name: cut(meshes[name], pose, scale) for name in active}
        donor_slice = cut(donor, pose, scale)
        donor_contours = sampled_segments(donor_slice, pose)
        native_contours = native_contour(gallbladder_mask, pose, scale)
        native_agreement = contour_error(native_contours, donor_contours, CT_LIMIT)
        if not native_agreement["pass"]:
            raise ValueError(
                f"The supporting gallbladder exterior misses its native contour: {key}"
            )
        shadow = shadow_probe(body_ct, chapter, slices, scale)
        shadow["scrub"] = scrub_visibility(body_ct, chapter, meshes, scale)
        shadows["chapters"][key] = shadow
        references[key] = {
            "pose": pose,
            "marks": wall_endpoints(chapter, slices, donor_slice),
            "contours": {
                name: sampled_segments(segments, pose).tolist()
                for name, segments in slices.items()
                if name in {WALL, LUMEN, chapter["shadowPart"]}
            },
            "surface": surface_agreement(body, meshes["biliary-torso"], pose, scale),
            "nativeDonorContour": native_agreement,
        }
        requests.append({"id": key, "pose": pose, "parts": active, "marks": chapter["marks"]})
    if set(references) != set(STONE_FOR):
        raise ValueError("The reference must cover all three supported stone chapters")
    shadows["sharedPlaneStoneShiftMm"] = abs(
        shadows["chapters"][LONGITUDINAL[0]]["shadowCenterMm"]
        - shadows["chapters"][LONGITUDINAL[1]]["shadowCenterMm"]
    )
    if shadows["sharedPlaneStoneShiftMm"] < 10:
        raise ValueError("The saved comparison does not demonstrate enough displacement")
    evidence = {"chapters": references, "shadows": shadows}
    output.mkdir(parents=True, exist_ok=True)
    rebuilt = output / "biliary-reference.json"
    write_json(rebuilt, evidence)
    if reference_path is not None and rebuilt.read_bytes() != reference_path.read_bytes():
        raise ValueError("The biliary reference differs from the independent replay")
    cuts = runtime_cuts(info, requests, scale, output)
    results = {}
    for chapter, reference in references.items():
        actual = cuts[chapter]
        contours = {}
        for part, points in reference["contours"].items():
            runtime = sampled_segments(
                loop_segments(actual["sections"][part].get("loops", [])), reference["pose"]
            )
            error = contour_error(np.asarray(points), runtime, AUTHORED_LIMIT)
            error["pass"] &= error["maxMm"] is not None and error["maxMm"] <= AUTHORED_LIMIT
            contours[part] = error
        calipers = {
            key: endpoint_error(points, actual["calipers"][key], AUTHORED_LIMIT, reference["pose"])
            for key, points in reference["marks"].items()
        }
        results[chapter] = {
            "contours": contours,
            "calipers": calipers,
            "nativeDonorContour": reference["nativeDonorContour"],
        }
    passed = all(
        row["pass"]
        for chapter in results.values()
        for name in ("contours", "calipers")
        for row in chapter[name].values()
    )
    write_json(
        output / "abdomen-accuracy.json",
        {"referenceSha256": digest(rebuilt), "pass": passed, "chapters": results},
    )
    write_json(output / "shadow-witness.json", shadows)
    if not passed:
        raise ValueError(
            "Biliary authored cuts or individual endpoints miss their independent limit"
        )
    return {"cuts": cuts, "shadows": shadows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run_gate(json.loads(args.visit.read_bytes()), args.frozen, args.reference, args.output)


if __name__ == "__main__":
    main()
