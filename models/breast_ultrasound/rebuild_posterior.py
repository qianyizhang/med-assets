"""Replay the shared chest-wall backing in the authored breast case."""

import argparse
import json
from pathlib import Path

from breast_anatomy import load_anatomy
from breast_layers import survey_supine_profile
from breast_nipple import focused_anatomy
from med_assets.artifacts import verify_bytes, verify_payload
from prepare_scenes import mesh_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skin", type=Path, help="Exact female HRA skin GLB")
    parser.add_argument("destination", type=Path, help="Fresh directory")
    args = parser.parse_args()
    ledger = json.loads((HERE / "posterior_reference.json").read_bytes())
    for path, body in ledger["sources"].items():
        verify_payload(ROOT / path, {"path": path, **body})
    verify_payload(args.skin, {"path": str(args.skin), **ledger["skin"]})
    baseline = load_anatomy(args.skin)
    placed = (baseline, survey_supine_profile(baseline), focused_anatomy(baseline))
    claim = ledger["exports"]["chest_wall"]
    original, survey, focused = [
        verify_bytes(mesh_bytes(*item.meshes["chest_wall"]), claim) for item in placed
    ]
    assert original == survey == focused
    args.destination.mkdir(parents=True)
    with (args.destination / "chest-wall.mesh").open("xb") as output:
        output.write(original)


if __name__ == "__main__":
    main()
