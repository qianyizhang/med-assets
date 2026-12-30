"""Replay the hip study with the shared native selection."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from z_nerve import HIP, SOURCE_SHA, build_single, check_inputs

NAMES = HIP.names
LIMITS = HIP.scope


def build(source, output):
    build_single(HIP, "right-sciatic-hip.glb", source, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    build(args.source, args.out)
