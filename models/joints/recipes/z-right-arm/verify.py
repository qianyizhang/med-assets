"""Verify right arm build, source edits and negative cases in Blender."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import STUDIES
from verify_z_limb import verify

ACTIVE = (
    "models/joints/exports/z-elbow-r02/elbow_z_native.glb",
    "models/joints/exports/z-shoulder-r02/shoulder_z_native.glb",
    "models/joints/exports/z-rotator-cuff-r01/right-rotator-cuff.glb",
    "models/peripheral_nerves/exports/ulnar-elbow-r02/right-ulnar-elbow.glb",
    "models/peripheral_nerves/exports/median-wrist-r01/right-median-wrist.glb",
)
BONES = {"Humerus.r"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    verify(STUDIES, ACTIVE, BONES, args.source)
