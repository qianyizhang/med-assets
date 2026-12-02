"""Contract the fitted envelope with the tested navigation algorithm in Blender."""

import json
import runpy
import struct
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INPUTS = json.loads((HERE / "inputs.json").read_bytes())


def reduce_torso(control_path, pose_path, candidate, *, control_sha256, donor_path, radius_mm):
    """Apply the protected contraction to one exact atlas fit and its saved poses."""
    trial = runpy.run_path(str(HERE.parent / "navigation-trial/build.py"))
    from med_assets.triangle_geometry import oriented

    raw = control_path.read_bytes()
    if sha256(raw).hexdigest() != control_sha256:
        raise ValueError("Fitted control differs from its pinned bytes")
    vertex_count, face_count = struct.unpack_from("<II", raw)
    points = np.frombuffer(raw, "<f4", count=3 * vertex_count, offset=8).reshape(-1, 3)
    faces = np.frombuffer(raw, "<u4", offset=8 + 12 * vertex_count).reshape(-1, 3)
    _, atlas, _, topology = trial["mesh_data"](trial["read_control"](donor_path))
    if (
        len(faces) != face_count
        or atlas.shape != points.shape
        or not np.array_equal(topology, faces)
    ):
        raise ValueError("Fitted envelope lost the pinned atlas vertex correspondence")

    frames = json.loads(pose_path.read_bytes())
    contacts = np.array([frame["contact"] for frame in frames])
    protected = np.logical_or.reduce(list(trial["protection"](atlas, faces).values()))
    radius = radius_mm / 1.5
    for begin in range(0, len(points), 4096):
        block = slice(begin, begin + 4096)
        delta = points[block, None] - contacts
        protected[block] |= ((delta * delta).sum(axis=2) <= radius * radius).any(axis=1)
    protected |= ((points == points.min(0)) | (points == points.max(0))).any(axis=1)
    protected_faces = faces[protected[faces].any(axis=1)]
    protected[protected_faces.ravel()] = True

    selected, _ = trial["simplify"](points.astype(float) * 0.0015, faces, protected)
    retained = set(map(tuple, oriented(selected)))
    if not all(tuple(face) in retained for face in oriented(protected_faces)):
        raise ValueError("Contraction changed a protected face")
    used, indices = np.unique(selected, return_inverse=True)
    packed = (
        struct.pack("<II", len(used), len(selected))
        + points[used].astype("<f4").tobytes()
        + indices.astype("<u4").tobytes()
    )
    with candidate.open("xb") as stream:
        stream.write(packed)


def main():
    control_path, pose_path, candidate = map(Path, sys.argv[sys.argv.index("--") + 1 :])
    reduce_torso(
        control_path,
        pose_path,
        candidate,
        control_sha256=INPUTS["retainedControlSha256"],
        donor_path=ROOT / INPUTS["registeredDonors"][0]["path"],
        radius_mm=INPUTS["contact"]["protectionRadiusMm"],
    )


if __name__ == "__main__":
    main()
