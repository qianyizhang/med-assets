"""Rebuild the four late-pregnancy scene ports from the authored fields."""

import argparse
import json
import os
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

OWNER = Path(__file__).resolve().parent
REPO = OWNER.parents[1]
STUDY = REPO / "experiments/ultrasound-sweep"
REFERENCE = OWNER / "reference.json"
BLENDER_BUILD = "fab76e95306d"


def surface(model, part, pitch, sigma):
    from gestational_anatomy import MATERNAL_PARTS

    field, lo, hi, _ = model.native_bounds(part)
    axes = [np.arange(a, b + pitch, pitch, dtype=np.float32) for a, b in zip(lo, hi, strict=True)]
    x, y, z = np.meshgrid(*axes, indexing="ij", sparse=True)
    distances = np.empty(tuple(map(len, axes)), np.float32)
    # Bound the working set of the analytic limb and face fields.
    for start in range(0, len(axes[2]), 12):
        block = slice(start, start + 12)
        distances[:, :, block] = field((x, y, z[:, :, block]))
    if any(np.min(np.take(distances, [0, -1], axis=axis)) <= 0 for axis in range(3)):
        raise ValueError(f"{part}: the modeled zero surface reaches the reference bounds")

    def extract(values):
        v, f, _, _ = marching_cubes(
            values, 0, spacing=(pitch,) * 3, gradient_direction="ascent", allow_degenerate=False
        )
        v = v.astype(np.float64) + lo
        if part not in MATERNAL_PARTS:
            v = np.einsum("ij,vj->vi", model.rotation, v) + model.stage.centre
        a, b, c = v[f].transpose(1, 0, 2)
        if np.einsum("ij,ij->", a, np.cross(b, c)) < 0:
            f = f[:, ::-1]
        return v, f

    return (
        extract(distances),
        extract(gaussian_filter(distances, sigma / pitch)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh replay directory")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    args = parser.parse_args()
    config = json.loads(REFERENCE.read_bytes())
    for entry in config["sourceFiles"]:
        path = REPO / entry["path"]
        if sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"The authored reference changed: {path}")

    from gestational_anatomy import Gestation

    model = Gestation("late")
    args.output.mkdir(parents=True)
    for part, settings in config["ports"].items():
        print(f"Sampling {part}", flush=True)
        (raw_v, raw_f), (v, f) = surface(
            model, part.replace("-", "_"), settings["samplePitchMm"], settings["fairingSigmaMm"]
        )
        np.savez(
            args.output / f"{part}.npz",
            reference_vertices=raw_v,
            reference_faces=raw_f,
            faired_vertices=v,
            faired_faces=f,
        )
    subprocess.run(
        [
            args.blender,
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "2",
            "--python-exit-code",
            "1",
            "--python",
            str(OWNER / "retopology.py"),
            "--",
            str(args.output.resolve()),
            BLENDER_BUILD,
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
