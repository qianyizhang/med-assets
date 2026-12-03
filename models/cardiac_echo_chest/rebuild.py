"""Replay the existing BodyParts3D contact surfaces into the governed package format."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from assetkit.recipe_inputs import load_recipe_asset

OWNER = Path(__file__).resolve().parent
ROOT = OWNER.parents[1]
TORSO = ROOT / "experiments/ultrasound-sweep/cardiac/torso"


def replay(destination: Path) -> None:
    record = load_recipe_asset(OWNER / "asset.record.json")
    inventory = json.loads((TORSO / "geometry.json").read_text())
    with tempfile.TemporaryDirectory(prefix="echo-chest-", dir=destination.parent) as temporary:
        subprocess.run(
            [sys.executable, TORSO / "build_torso.py", temporary],
            cwd=ROOT,
            check=True,
        )
        rebuilt = Path(temporary)
        if json.loads((rebuilt / "geometry.json").read_text()) != inventory:
            raise ValueError("BodyParts3D inputs or the packed surface inventory changed")
        for export in record["revisions"][0]["exports"]:
            name = export["id"]
            packed = (rebuilt / f"{name}.raw").read_bytes()
            if (
                packed != (TORSO / f"{name}.raw").read_bytes()
                or hashlib.sha256(packed).hexdigest() != export["sha256"]
                or len(packed) != export["bytes"]
            ):
                raise ValueError(f"BodyParts3D native replay changed for {name}")
            (destination / f"{name}.mesh").write_bytes(packed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh output directory for the three mesh files")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    replay(args.output)
