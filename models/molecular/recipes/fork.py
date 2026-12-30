"""Reduce four structural examples to open, DNA-aligned display surfaces."""

import json
from pathlib import Path

import gemmi
import numpy as np
from inputs import SOURCE
from surfaces import points, surface


def model(code):
    return gemmi.read_structure(str(SOURCE / f"{code}.cif.gz"))[0]


def frame(axis, up):
    x = axis / np.linalg.norm(axis)
    z = np.cross(x, up)
    z /= np.linalg.norm(z)
    return np.stack((x, np.cross(z, x), z)).T


def window(xyz, step):
    # Remove the front sector before smoothing. The continuous template,
    # product end and nick are the features to keep visible at film scale.
    x, y, z = xyz.T
    keep = (z < 0) | (abs(y) > 0.68 * z + 5 + 3 * np.cos(x * 0.12))
    return surface(xyz[keep], step, step * 1.06)


def polymerase(code, pcna):
    m = model(code)
    core = points(m["A"])
    clamp = np.vstack([points(m[c]) for c in pcna])
    primer = list(m["P"].get_polymer())
    start = points(primer[:8]).mean(0)
    end = points(primer[-8:]).mean(0)
    basis = frame(end - start, core.mean(0) - end)
    return {
        "core": window((core - end) @ basis, 3.55),
        "clamp": window((clamp - end) @ basis, 3.55),
    }


def helicase():
    m = model("7PFO")
    units = [points(m[c]) for c in "234567"]
    centers = np.array([unit.mean(0) for unit in units])
    origin = centers.mean(0)
    # Fit the axis of the six MCM subunits and direct it toward the duplex.
    axis = np.linalg.svd(centers - origin)[2][-1]
    if np.dot(axis, points(m["N"]).mean(0) - origin) < 0:
        axis *= -1
    basis = frame(axis, centers[0] - origin)
    return [window((unit - origin) @ basis, 4.1) for unit in units]


def ligase():
    m = model("1X9N")
    protein = points(m["A"])
    nick = np.vstack([points(m[c]) for c in "BC"]).mean(0)
    axis = points(m["C"]).mean(0) - points(m["B"]).mean(0)
    return window((protein - nick) @ frame(axis, protein.mean(0) - nick), 3.3)


def main():
    surfaces = {
        "leading": polymerase("9B8T", "BCD"),
        "lagging": polymerase("6TNY", "EFG"),
        "ring": helicase(),
        "ligase": ligase(),
    }
    (Path.cwd() / "fork.json").write_text(json.dumps(surfaces, separators=(",", ":")))


if __name__ == "__main__":
    main()
