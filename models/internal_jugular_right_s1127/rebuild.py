"""Replay the retained packed right jugular display from the s1127 contrast trace."""

import argparse
from hashlib import sha256
from pathlib import Path

from build_carotid import resolved_vessel, vessel_mesh
from build_study import volume
from build_thyroid import AFFINE, CT_SHA, PINS, SHAPE
from carotid_vein import right_jugular
from verify_carotid import verify_levelset, verify_vein

from assetkit.recipe_inputs import load_recipe_asset

HERE = Path(__file__).resolve().parent
SLOT = "internal_jugular_vein_right"
ARTERY = "common_carotid_artery_right"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--case", type=Path, required=True, help="Pinned public s1127 CT and labels"
    )
    parser.add_argument("--work", type=Path, required=True, help="Fresh output directory")
    args = parser.parse_args()
    record = load_recipe_asset(HERE / "asset.record.json")
    (revision,) = record["revisions"]
    (port,) = revision["exports"]

    ct = volume(args.case / "ct.nii.gz", CT_SHA, "<i2", SHAPE, AFFINE)
    artery = volume(args.case / f"segmentations/{ARTERY}.nii.gz", PINS[ARTERY], "u1", SHAPE, AFFINE)
    trace = right_jugular(ct, artery)
    verify_vein(args.case, ct, {SLOT: trace, ARTERY: artery})
    field = resolved_vessel(trace)
    verify_levelset(trace, field)
    packed = vessel_mesh(field)
    digest = sha256(packed).hexdigest()
    if (digest, len(packed)) != (port["sha256"], port["bytes"]):
        raise ValueError("The right trace display differs from the retained packed identity")
    args.work.mkdir(parents=True)
    path = args.work / f"{port['id']}.mesh"
    with path.open("xb") as stream:
        stream.write(packed)
    print(f"{digest}  {len(packed)} bytes  {path}")


if __name__ == "__main__":
    main()
