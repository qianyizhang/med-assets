"""Verify right leg build, source edits and negative cases in Blender."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import STUDIES
from verify_z_limb import verify

ACTIVE = (
    "models/joints/exports/z-knee-r01/knee_z_native.glb",
    "assemblies/musculoskeletal-teaching/2026-10-23/achilles-right-context.glb",
    "models/peripheral_nerves/exports/sciatic-hip-r01/right-sciatic-hip.glb",
)
BONES = {"Femur.r", "Tibia.r", "Fibula.r"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    verify(STUDIES, ACTIVE, BONES, args.source)
