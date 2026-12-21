"""Replay the extended junction using the original graft, vessel roots and registered frame."""

import argparse
from pathlib import Path

from arch_fit import AO, PA, PATHS
from build import build

# x, y, z, inner radius and wall in fetal mm. Keep both inferior ends of
# the aortic course and the outflow root at their original locked ports.
AORTA = [
    [-1.74, 5.07, 62.37, 1.82, 0.43],
    [-1.29, 3.91, 63.94, 1.77, 0.43],
    [-1.40, 2.08, 64.72, 1.71, 0.42],
    [-1.92, 0.12, 64.99, 1.66, 0.43],
    [-2.89, -2.23, 65.1, 1.59, 0.42],
    [-3.69, -4.32, 65.09, 1.58, 0.42],
    [-4.2, -6.21, 65.04, 1.55, 0.42],
    [-4.61, -7.89, 64.59, 1.51, 0.42],
    [-4.73, -9.92, 62.77, 1.48, 0.41],
]
DUCTUS = [
    [-8.14, 8.64, 62.12, 2.29, 0.43],
    [-8.48, 6.13, 63.24, 2.18, 0.43],
    [-8.19, 3.93, 63.78, 2.04, 0.44],
    [-7.37, 1.38, 64.24, 1.92, 0.44],
    [-6.53, -0.72, 64.52, 1.8, 0.42],
    [-5.61, -3.27, 64.81, 1.71, 0.42],
    [-4.19, -6.15, 64.97, 1.62, 0.41],
]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    # Set the recipe in this one-shot process only. Importing this module
    # leaves the earlier assembly available for its own exact replay.
    PATHS[AO] = PATHS[AO][:2] + AORTA + PATHS[AO][-2:]
    PATHS[PA] = PATHS[PA][:2] + DUCTUS
    build(args.out)
