"""Build the common thyroid and carotid s1127 exterior in the native CT grid."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import build_carotid as carotid
import numpy as np
from assetkit.ultrasound.compact import load_visit
from build_thyroid import aperture_profile
from carotid_surface import conform_neck as carotid_window
from delivery import decode_mesh
from display_neck import conform_neck as thyroid_window
from display_neck import fitted_neck
from fit_abdomen import outer_contact_offsets, ramp
from prepare_scenes import mesh_bytes
from scipy.spatial import cKDTree
from verify_breast_contact import deform_skin, footprint_hits

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def read_poses(case):
    for folder, claims in ((case, INPUTS["caseFiles"]), (ROOT, INPUTS["donors"])):
        for name, pin in claims.items():
            raw = (folder / name).read_bytes()
            if len(raw) != pin["bytes"] or sha256(raw).hexdigest() != pin["sha256"]:
                raise ValueError(f"Incorrect s1127 input: {name}")
    paths = {}
    for route, digest in INPUTS["poseMembers"].items():
        with ZipFile(
            ROOT / "experiments/ultrasound-sweep/gallery-discovery" / f"{route}.zip"
        ) as archive:
            raw = archive.read("poses.json")
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Incorrect s1127 acquisition: {route}")
        paths[route] = json.loads(raw)
    return paths


def worked_retries():
    declaration, _ = load_visit(
        ROOT / "lessons/ultrasound-anatomy/visits/thyroid-limited/visit.json"
    )
    return [
        ch
        for ch in declaration["record"]["workedSlicer"]["chapters"]
        if ch["id"] in ("thyroid-long-limited", "thyroid-left-lower-retry")
    ]


def seat_worked_retries(vertices, faces, chapters):
    # These two CT windows share the lateral edge of the left carotid lens.
    # Use the smallest smooth anterior correction inside the 0.5 mm thyroid gate.
    origins, beams = (np.array([ch["pose"][k] for ch in chapters]) for k in ("contact", "beam"))
    error = outer_contact_offsets(vertices, faces, origins, beams)
    targets = origins + beams * error[:, None] / 1.5

    def window(points):
        separation = points[:, None, [0, 2]] - targets[None, :, [0, 2]]
        return np.exp(-np.sum(separation**2, axis=2) / (2 * 1.5**2))

    for _ in range(3):
        residual = outer_contact_offsets(vertices, faces, origins, beams)
        amplitude = np.linalg.solve(window(targets), (residual - 0.46) * (-beams[:, 1]) / 1.5)
        vertices[:, 1] += np.einsum("ij,j->i", window(vertices), amplitude) * ramp(
            (vertices[:, 1] - 135) / 12
        )
    return vertices


def fit(case, paths, chapters):
    ct, masks, obstruction = carotid.load_inputs(case)
    shell, _, _ = carotid.body_surface(ct)
    native = carotid.neck_surface(shell)
    query = carotid.anterior_query_mesh(native)
    anchors = np.array(
        [
            frame["contact"]
            for track in carotid.read_tracks()
            for frame, _ in carotid.raw_poses(
                track,
                carotid.centerline(masks[track["organ"]]),
                shell,
                query,
                ct,
                masks[track["organ"]],
                obstruction,
                None,
            )
        ]
    )
    frames = [f for sequence in paths.values() for f in sequence]
    contacts, beams = (np.array([f[k] for f in frames]) for k in ("contact", "beam"))

    def combined(vertices, faces, shell, _contacts):
        thyroid, carotids = (
            np.array(
                [f["contact"] for key, seq in paths.items() if key.startswith(region) for f in seq]
            )
            for region in ("thyroid", "carotid")
        )
        base = carotid_window(vertices, faces, shell, anchors)
        target = thyroid_window(vertices, faces, shell, thyroid)
        projection = vertices[:, [0, 2]]
        dt, dc = (cKDTree(points[:, [0, 2]]).query(projection)[0] for points in (thyroid, carotids))
        weight = ramp(0.5 + (dc - dt) / 8) * (1 - ramp((dt - 14) / 12))
        # The thyroid registration describes anterior skin below the jaw. Keep the
        # carotid donor posture through the back of the neck and the upper head.
        weight *= ramp((vertices[:, 1] - 100) / 36)
        weight *= 1 - ramp((vertices[:, 2] - 394) / 12)
        return base + weight[:, None] * (target - base)

    vertices, faces, _ = fitted_neck(
        case, shell, contacts, beams, shape=carotid.SHAPE, affine=carotid.AFFINE, conformer=combined
    )
    vertices, faces = carotid.refine_contact_skin(vertices, faces, contacts.mean(0), radius=41)
    # Use the coordinates that the packed control stores when fitting the last two seats.
    vertices, faces = decode_mesh(mesh_bytes(vertices, faces), "native neck fit")
    vertices = seat_worked_retries(vertices.astype(float), faces, chapters)
    return mesh_bytes(vertices, faces)


def verify(raw, paths, chapters):
    vertices, faces = decode_mesh(raw, "packed shared neck")
    body = (vertices.astype(float), faces)
    if len(faces) > INPUTS["budget"]["hardTriangles"] or len(raw) > INPUTS["budget"]["hardBytes"]:
        raise ValueError("Shared neck exceeds its budget")
    results = {}
    for route, frames in paths.items():
        if route.startswith("thyroid"):
            axes = tuple(np.array([f[k] for f in frames]) for k in ("contact", "beam", "width"))
            hits = aperture_profile(body, *axes, 44)[0]
            error = np.max(abs(hits[:, 8]))
            limit = INPUTS["maximumThyroidCenterMm"]
        else:
            hits = [
                footprint_hits(
                    deform_skin(body, frame, 0),
                    frame,
                    np.linspace(
                        -frame["contactRig"]["faceWidthMm"] / 2,
                        frame["contactRig"]["faceWidthMm"] / 2,
                        35,
                    ),
                    np.linspace(-3, 3, 15),
                )
                for frame in frames
            ]
            error = np.max(np.abs(hits))
            limit = INPUTS["maximumCarotidApertureMm"]
        if not np.isfinite(error) or error > limit:
            raise ValueError(f"{route} contact exceeds {limit}: {error}")
        results[route] = float(error)
    for ch in chapters:
        pose = ch["pose"]
        contact, width, beam = (np.array(pose[k]) for k in ("contact", "width", "beam"))
        offsets = (np.arange(ch["frames"]) - ch["evidenceFrame"]) * ch["stepMm"] / 1.5
        origins = contact + offsets[:, None] * np.cross(width, beam)
        error = np.max(
            abs(outer_contact_offsets(*body, origins, np.broadcast_to(beam, origins.shape)))
        )
        if not np.isfinite(error) or error > INPUTS["maximumThyroidCenterMm"]:
            raise ValueError(f"Unseated Worked retry: {ch['id']}")
        results[ch["id"]] = float(error)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    if INPUTS["blenderCommit"] not in subprocess.check_output(
        [str(args.blender), "--version"], text=True
    ):
        raise ValueError("Use the pinned Blender build")
    paths = read_poses(args.case)
    chapters = worked_retries()
    raw = fit(args.case, paths, chapters)
    args.work.mkdir()
    source, poses, output = (args.work / f for f in ("control.mesh", "poses.json", "torso.mesh"))
    source.write_bytes(raw)
    poses.write_text(json.dumps(paths))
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
    result = verify(output.read_bytes(), paths, chapters)
    (args.work / "verification.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
