"""Build one HRA breast-fat envelope for native and supine teaching routes."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np

from rebuild import INPUTS, ROOT, prepare, retained_inputs

HERE = Path(__file__).resolve().parent
SHARED = json.loads((HERE / "shared-inputs.json").read_bytes())


def focused_saved_faces(points, faces, poses, field_width_mm, depth_mm):
    """Keep source triangles that can touch the saved focused imaging field."""
    kept = np.zeros(len(faces), dtype=bool)
    margin = SHARED["focusedFieldMarginMm"]
    lower = (-field_width_mm / 2 - margin, -margin, -margin)
    upper = (field_width_mm / 2 + margin, depth_mm + margin, margin)
    for frame in (12, 48):
        pose = poses[frame]
        width, beam = (np.asarray(pose[key]) for key in ("width", "beam"))
        axes = np.vstack((width, beam, np.cross(width, beam)))
        local = np.einsum("vi,ji->vj", (points.astype(float) - pose["contact"]) * 1.5, axes)
        corners = local[faces]
        kept |= ((corners.max(1) >= lower) & (corners.min(1) <= upper)).all(1)
    return kept


def prepare_shared(work):
    for path, expected in SHARED["additionalInputs"].items():
        data = (ROOT / path).read_bytes()
        if {"sha256": sha256(data).hexdigest(), "bytes": len(data)} != expected:
            raise ValueError(f"Shared fat input changed: {path}")
    prepare(work)
    with np.load(work / "breast-protected.npz", allow_pickle=False) as survey:
        faces, locks, protected = (survey[key].copy() for key in ("faces", "locked", "protected"))
    with np.load(work / "breast-subareolar-protected.npz", allow_pickle=False) as focused:
        points = focused["points"]
        if not np.array_equal(focused["faces"], faces):
            raise ValueError("Supine and native controls must preserve corresponding source indices")
    route = INPUTS["routes"]["breast-subareolar"]
    poses, _ = retained_inputs(route)
    focused_cuts = focused_saved_faces(points, faces, poses, route["fieldWidthMm"], route["sectorDepthMm"])
    locks[faces[focused_cuts].ravel()] = True
    protected |= focused_cuts
    if int(focused_cuts.sum()) != SHARED["focusedProtectedFaces"]:
        raise ValueError("Focused section source guards changed")
    np.savez(work / "native-protected.npz", points=points, locked=locks, protected=protected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--blender", type=Path, required=True)
    args = parser.parse_args()
    if INPUTS["blenderCommit"] not in subprocess.check_output([str(args.blender), "--version"], text=True):
        raise ValueError("Use the pinned Blender executable")
    work = args.work.resolve()
    work.mkdir()
    prepare_shared(work)
    subprocess.run(
        [str(args.blender), "--background", "--factory-startup", "--disable-autoexec",
         "--python-exit-code", "1", "--python", str(HERE / "reduce_shared.py"), "--", str(work)],
        check=True,
    )


if __name__ == "__main__":
    main()
