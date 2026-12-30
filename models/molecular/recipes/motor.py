"""Pack one 6TA4 motor domain and a shallow relief of its tubulin pair."""

import json
from pathlib import Path

import gemmi
import numpy as np
from inputs import SOURCE
from scipy.ndimage import gaussian_filter
from surfaces import points, surface


def main():
    deposit = gemmi.read_structure(str(SOURCE / "6TA4.cif.gz"))
    alpha, beta, head = (points(deposit[0][key]) for key in "ABK")
    # The author chain IDs differ from the mmCIF label IDs. Use a right-handed
    # frame along the pair, with the motor reaching up to the rail.
    along = beta.mean(0) - alpha.mean(0)
    half = np.linalg.norm(along)
    along /= half
    origin = (alpha.mean(0) + beta.mean(0)) / 2
    side = np.cross(along, origin - head.mean(0))
    side /= np.linalg.norm(side)
    frame = np.stack((along, np.cross(side, along), side)).T
    motor = (head - head.mean(0)) @ frame

    # Project the outer face onto a repeating patch. An attenuated relief
    # preserves the clefts at a distance without making a pile of beads.
    x, y, z = ((np.vstack((alpha, beta)) - origin) @ frame).T
    weight = np.exp(-y / 5)
    patch = np.zeros((12, 24))
    np.add.at(
        patch,
        (np.rint(z / 4).astype(int) % 12, np.rint(x * 12 / half).astype(int) % 24),
        weight,
    )
    relief = np.log(gaussian_filter(patch, 0.98, mode="wrap"))
    relief -= relief.mean()
    packed = {
        "head": surface(motor, 2.15, 2.45),
        "wall": np.rint(relief * 100).astype(int).tolist(),
    }
    (Path.cwd() / "motor.json").write_text(json.dumps(packed, separators=(",", ":")))


if __name__ == "__main__":
    main()
