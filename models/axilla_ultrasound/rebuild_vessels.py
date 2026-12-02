"""Replay the two existing authored axillary vessel bodies from pinned HRA placement."""

import argparse
from pathlib import Path

from axilla_anatomy import load_anatomy
from prepare_scenes import mesh_bytes

SLOTS = ("axillary_artery", "axillary_vein")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Pinned HRA female skin v1.3 GLB")
    parser.add_argument("destination", type=Path, help="Fresh output directory")
    args = parser.parse_args()
    anatomy = load_anatomy(args.skin)
    args.destination.mkdir(parents=True)
    for slot in SLOTS:
        with (args.destination / f"{slot.replace('_', '-')}.mesh").open("xb") as target:
            target.write(mesh_bytes(*anatomy.meshes[slot]))


if __name__ == "__main__":
    main()
