"""Fit the registered skin donor across ten reviewed s1233 abdominal probe windows."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from assetkit.ultrasound.compact import load_visit
from build_abdomen import FIT_RIBS, PINS, RIB_REGIONS, exterior_inputs
from build_study import body_surface, volume
from delivery import decode_mesh
from display_body import exterior_exports, fitted_surface, load_body_atlas
from fit_abdomen import fit_window, outer_contact_offsets, ramp
from prepare_scenes import mesh_bytes
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())
OFFSETS_MM = np.arange(-18, 19, 6)


def saved_paths():
    result = {}
    for route, expected in INPUTS["poseMembers"].items():
        with ZipFile(
            ROOT / "experiments/ultrasound-sweep/gallery-discovery" / f"{route}.zip"
        ) as archive:
            raw = archive.read("poses.json")
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Wrong saved acquisition for {route}")
        result[route] = json.loads(raw)
    return result


def directions(route, beam):
    yield beam
    if route.startswith("kidney-"):
        yield np.array([1 if route == "kidney-left" else -1, 0, 0])
    elif route not in ("spleen", "gallbladder"):
        yield np.array([0, -1, 0])


def hit_vertices(points, faces, frames, route):
    """Protect triangles at the first skin crossing of each saved aperture ray."""
    from contact_rays import hit_faces

    found = []
    for frame in frames:
        width = np.asarray(frame["width"])
        for beam in directions(route, np.asarray(frame["beam"])):
            projected = width - np.dot(beam, width) * beam
            length = np.linalg.norm(projected)
            plane = frame | {"beam": beam, "width": projected / length}
            indices, _ = hit_faces(points, faces, plane, OFFSETS_MM * length, [0])
            found.extend(indices)
    return np.unique(faces[found])


def worked_screening_paths():
    """The lateral repeat and iliac views extend beyond the standalone screening path."""
    frames = []
    for visit in ("aaa-negative", "aaa-positive", "aaa-indeterminate"):
        declaration, _ = load_visit(
            ROOT / "lessons/ultrasound-anatomy/visits" / visit / "visit.json"
        )
        for chapter in declaration["record"]["workedSlicer"]["chapters"]:
            if "poses" in chapter:
                frames.extend(chapter["poses"])
            elif "ct" in chapter:
                frames.extend(frame["pose"] for frame in chapter["ct"]["frames"])
            else:
                frames.append(chapter["pose"])
    # Adjacent saved frames share vertices. Protect the whole contact neighborhood.
    return np.asarray([frame["contact"] for frame in frames])


def fit(case, routes):
    donors = [
        {"path": source.path, "sha256": source.sha256, "bytes": source.bytes}
        for source in exterior_exports(ROOT)
    ]
    if (
        donors != INPUTS["registeredDonors"]
        or {name: PINS[name] for name in FIT_RIBS} != INPUTS["registrationMaskSha256"]
    ):
        raise ValueError("Unexpected s1233 registration inputs")
    shell, skin, _ = body_surface(volume(case / "ct.nii.gz", INPUTS["caseCtSha256"], "<i2"))
    tracks = [{"id": route, "exterior": "fitted-atlas"} for route in routes]
    native, faces, (base, arm), _ = exterior_inputs(case, tracks)
    ribs = np.logical_or.reduce(
        [volume(case / "segmentations" / f"{name}.nii.gz", PINS[name], "u1") for name in FIT_RIBS]
    )
    rib_surface = marching_cubes(gaussian_filter(ribs.astype("f"), 0.85), 0.5, step_size=2)[0]
    distances, displacements = [], []
    worked = worked_screening_paths()
    for route, frames in routes.items():
        contacts, beams = (np.asarray([frame[k] for frame in frames]) for k in ("contact", "beam"))
        lateral = route in RIB_REGIONS
        if route == "gallbladder":
            window, topology = fitted_surface(skin, rib_surface, contacts, load_body_atlas())
            if (
                not np.array_equal(topology, faces)
                or sha256(mesh_bytes(window, faces)).hexdigest()
                != INPUTS["gallbladderControlSha256"]
            ):
                raise ValueError("Unexpected gallbladder registration")
        else:
            window = fit_window(
                base if lateral else native,
                shell,
                contacts,
                beams,
                arm if lateral else np.zeros(len(arm)),
                axis=0 if lateral else None,
            )
        ids = hit_vertices(window, faces, frames, route)
        if route == "aortic-screening":
            near = cKDTree(worked).query(window)[0] < 15
            ids = np.union1d(ids, np.flatnonzero(near))
        distances.append(cKDTree(base[ids]).query(base)[0])
        displacements.append(window - base)
    distance = np.array(distances)
    weights = 1 / np.maximum(distance, 0.00001) ** 4
    delta = np.einsum("rv,rvc->vc", weights, displacements) / weights.sum(axis=0)[:, None]
    fade = 1 - ramp((distance.min(axis=0) - 38) / 42)
    return mesh_bytes(base + delta * fade[:, None], faces)


def verify(control, candidate, routes):
    original, reduced = [
        decode_mesh(data, "shared abdominal torso") for data in (control, candidate)
    ]
    if (
        len(reduced[1]) > INPUTS["budget"]["hardTriangles"]
        or len(candidate) > INPUTS["budget"]["hardBytes"]
    ):
        raise ValueError("Shared abdominal torso exceeds its budget")
    results = {}
    for route, frames in routes.items():
        contacts, width, beams = (
            np.array([f[k] for f in frames]) for k in ("contact", "width", "beam")
        )
        centers, changes = [], []
        for axis in directions(route, beams):
            direction = np.broadcast_to(axis, beams.shape)
            for offset in OFFSETS_MM:
                origins = contacts + width * offset / 1.5
                before, after = (
                    outer_contact_offsets(*body, origins, direction) for body in (original, reduced)
                )
                changes.append(float(np.max(abs(after - before))))
                if offset == 0:
                    centers.append(float(np.max(abs(after))))
        results[route] = {
            "maximumCenterMm": max(centers),
            "maximumDecimationChangeMm": max(changes),
        }
        if (
            max(centers) > INPUTS["maximumCenterMm"]
            or max(changes) > INPUTS["maximumDecimationChangeMm"]
        ):
            raise ValueError(f"{route} misses its contact gate: {results[route]}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--blender", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    args = parser.parse_args()
    if INPUTS["tools"]["blenderCommit"] not in subprocess.check_output(
        [str(args.blender), "--version"], text=True
    ):
        raise ValueError("Use the pinned Blender build")
    routes = saved_paths()
    control = fit(args.case, routes)
    args.work.mkdir()
    source, poses, output = (args.work / n for n in ("control.mesh", "poses.json", "torso.mesh"))
    source.write_bytes(control)
    poses.write_text(json.dumps([frame for frames in routes.values() for frame in frames]))
    subprocess.run(
        [
            str(args.blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "4",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "reduce.py"),
            "--",
            str(source),
            str(poses),
            str(output),
        ],
        check=True,
    )
    results = verify(control, output.read_bytes(), routes)
    (args.work / "verification.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
