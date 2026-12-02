"""Replay the exact authored deep muscle context in the right axilla case."""

import argparse
import json
from pathlib import Path

from axilla_anatomy import load_anatomy
from med_assets.artifacts import verify_bytes, verify_payload
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Exact female HRA skin GLB")
    parser.add_argument("destination", type=Path, help="Fresh directory")
    args = parser.parse_args()
    ledger = json.loads((HERE / "muscle_reference.json").read_bytes())
    for path, body in ledger["sources"].items():
        verify_payload(ROOT / path, {"path": path, **body})
    verify_payload(args.skin, {"path": str(args.skin), **ledger["skin"]})
    anatomy = load_anatomy(args.skin)
    exact = verify_bytes(mesh_bytes(*anatomy.meshes["axillary_muscle"]), ledger["export"])
    args.destination.mkdir(parents=True)
    with (args.destination / "axillary-muscle.mesh").open("xb") as output:
        output.write(exact)


if __name__ == "__main__":
    main()
